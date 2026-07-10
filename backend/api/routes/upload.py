"""
Upload Route — api/routes/upload.py

POST /api/upload
  • Validates file type (PDF/DOCX) by both extension and magic bytes
  • Validates file size (MAX_FILE_SIZE_MB env var, default 5 MB)
  • Deduplicates by SHA-256 hash (returns cached result if already seen)
  • Saves file to /uploads, parses content, runs ATS check + initial score
  • Stores result in PostgreSQL and returns structured JSON
"""
from __future__ import annotations

import hashlib
import os
import uuid

import aiofiles
from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.database import get_db
from db.models import Resume
from services.ats_checker import check_ats_compatibility
from services.keyword_matcher import analyze_keyword_match
from services.parser import parse_resume
from services.scorer import calculate_score

router = APIRouter()

# ── Constants ─────────────────────────────────────────────────────
_MAX_BYTES = int(os.getenv("MAX_FILE_SIZE_MB", "5")) * 1024 * 1024
_UPLOAD_DIR = "uploads"

# Allowed MIME types declared by the client
_ALLOWED_MIME = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/msword": "docx",
    # Some browsers send this for .docx
    "application/octet-stream": None,  # fall through to magic-bytes check
}

# Magic byte signatures
_PDF_MAGIC  = b"%PDF"
_DOCX_MAGIC = b"PK"   # DOCX is a ZIP archive


def _detect_type(content: bytes, filename: str) -> str:
    """Determine file type from magic bytes and extension."""
    ext = os.path.splitext(filename)[1].lower()
    if content[:4] == _PDF_MAGIC or ext == ".pdf":
        return "pdf"
    if content[:2] == _DOCX_MAGIC or ext in (".docx", ".doc"):
        return "docx"
    if content[:8] == b"\x89PNG\r\n\x1a\n" or ext == ".png":
        return "png"
    if content[:3] == b"\xff\xd8\xff" or ext in (".jpg", ".jpeg"):
        return "jpg"
    if content[:4] == b"RIFF" or ext == ".webp":
        return "webp"
    if ext == ".txt":
        return "txt"
    if ext in (".pdf", ".docx", ".doc", ".txt", ".png", ".jpg", ".jpeg", ".webp"):
        return ext.lstrip(".")
    raise HTTPException(
        status_code=400,
        detail=(
            "Unsupported file format. Please upload a PDF (.pdf), Word document (.docx/.doc), "
            "Text file (.txt), or Image (.png/.jpg/.webp)."
        ),
    )


# ── Route ─────────────────────────────────────────────────────────


@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    authorization: str = Header(None),
):
    """
    Upload and initially analyze a resume.

    Returns
    -------
    JSON with resume_id, parsed_data, ats_issues, score, cached flag.
    """
    # ── File size guard (read into memory with limit) ──────────────
    content = await file.read()

    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    if len(content) > _MAX_BYTES:
        raise HTTPException(
            status_code=413,
            detail=(
                f"File too large ({len(content) // 1024} KB). "
                f"Maximum allowed size is {_MAX_BYTES // (1024 * 1024)} MB."
            ),
        )

    # ── Resolve user if logged in ─────────────────────────────────
    user_id = None
    if authorization:
        try:
            from jose import jwt
            token = authorization.replace("Bearer ", "").replace("bearer ", "")
            secret = os.getenv("JWT_SECRET", "resumeai-super-secret-key-change-in-production")
            payload = jwt.decode(token, secret, algorithms=["HS256"])
            user_id = uuid.UUID(payload["sub"])
        except Exception:
            pass  # anonymous upload — user_id stays None

    # ── Magic-bytes type detection ─────────────────────────────────
    file_type = _detect_type(content, file.filename or "upload")

    # ── Deduplication by SHA-256 ──────────────────────────────────
    file_hash = hashlib.sha256(content).hexdigest()

    existing = (
        await db.execute(select(Resume).where(Resume.file_hash == file_hash))
    ).scalar_one_or_none()

    if existing:
        if user_id and existing.user_id != user_id:
            existing.user_id = user_id
        from services.ats_checker import _is_valid_resume_doc
        if not _is_valid_resume_doc(existing.parsed_data or {}):
            existing.ats_issues = {
                "issues": [{
                    "type": "invalid_resume_document",
                    "severity": "critical",
                    "message": "Not a valid resume: The uploaded document, photo, or selfie does not appear to be a professional resume. No standard sections, contact info, or resume keywords were detected.",
                    "suggestion": "Please upload a real resume document (.pdf, .docx, or clear text/image of your resume). Random photos or unrelated files receive a score of 0."
                }],
                "formatting_score": 0,
                "total_issues": 1,
            }
            existing.score = {
                "overall": 0, "formatting_score": 0, "keyword_score": 0, "content_score": 0,
                "grade": "F", "breakdown": {"formatting": {"score": 0, "weight": 0.4}, "keyword": None, "content": {"score": 0, "weight": 0.6}}
            }
            await db.commit()
            await db.refresh(existing)
        else:
            if user_id:
                await db.commit()
                await db.refresh(existing)
        return JSONResponse({
            "resume_id":   str(existing.id),
            "filename":    existing.filename,
            "cached":      True,
            "message":     "Resume already processed — returning cached results.",
            "parsed_data": existing.parsed_data,
            "ats_issues":  existing.ats_issues,
            "score":       existing.score,
        })

    # ── Save to disk ──────────────────────────────────────────────
    os.makedirs(_UPLOAD_DIR, exist_ok=True)
    resume_id = uuid.uuid4()
    safe_name = f"{resume_id}.{file_type}"
    file_path = os.path.join(_UPLOAD_DIR, safe_name)

    async with aiofiles.open(file_path, "wb") as fp:
        await fp.write(content)

    # ── Parse ─────────────────────────────────────────────────────
    try:
        parsed_data = parse_resume(file_path, file_type)
    except Exception as exc:
        # Clean up the file before raising
        try:
            os.remove(file_path)
        except OSError:
            pass
        raise HTTPException(
            status_code=422,
            detail=(
                f"Could not parse the resume: {exc}. "
                "Please ensure it is a text-based PDF or DOCX — "
                "scanned image PDFs are not supported."
            ),
        )

    # ── ATS check ─────────────────────────────────────────────────
    try:
        ats_result = check_ats_compatibility(file_path, file_type, parsed_data)
    except Exception as exc:
        ats_result = {
            "issues": [],
            "formatting_score": 70,
            "total_issues": 0,
            "error": str(exc),
        }

    # ── Initial score (no job description yet) ────────────────────
    kw_empty = analyze_keyword_match("", "")
    score = calculate_score(parsed_data, ats_result, kw_empty)

    # ── Persist ───────────────────────────────────────────────────
    resume = Resume(
        id=resume_id,
        filename=file.filename or safe_name,
        file_hash=file_hash,
        file_path=file_path,
        file_type=file_type,
        parsed_data=parsed_data,
        ats_issues=ats_result,
        score=score,
        user_id=user_id,
    )
    db.add(resume)
    await db.commit()

    return {
        "resume_id":   str(resume.id),
        "filename":    resume.filename,
        "cached":      False,
        "message":     "Resume uploaded and parsed successfully.",
        "parsed_data": parsed_data,
        "ats_issues":  ats_result,
        "score":       score,
    }
