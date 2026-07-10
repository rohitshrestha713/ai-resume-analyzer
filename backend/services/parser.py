"""
Resume Parser — services/parser.py
Extracts structured data from PDF and DOCX resume files.

Supports:
  • PDF  — via PyMuPDF (fitz) for accurate text + layout info
  • DOCX — via python-docx

Extracted fields
  name, email, phone, linkedin, summary, experience,
  education, skills (list), certifications, raw_text,
  page_count, has_images
"""
from __future__ import annotations

import re
from typing import Optional

import fitz  # PyMuPDF
import docx

# ── spaCy (optional — used for NER-based name extraction) ─────────
try:
    import spacy

    _nlp = spacy.load("en_core_web_sm")
except Exception:
    _nlp = None


# ── Public entry point ────────────────────────────────────────────


def parse_resume(file_path: str, file_type: str) -> dict:
    """
    Parse a resume file and return a structured dict.

    Parameters
    ----------
    file_path : str   Absolute path to the saved upload file.
    file_type : str   "pdf" or "docx"

    Returns
    -------
    dict with keys:
        name, email, phone, linkedin, summary, experience,
        education, skills, certifications,
        raw_text, page_count, has_images
    """
    if file_type == "pdf":
        raw_text, meta = _parse_pdf(file_path)
    elif file_type in ("docx", "doc"):
        raw_text, meta = _parse_docx(file_path)
    elif file_type in ("png", "jpg", "jpeg", "webp", "image"):
        raw_text, meta = _parse_image(file_path)
    elif file_type == "txt":
        raw_text, meta = _parse_txt(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_type!r}")

    structured = _extract_structured(raw_text)
    structured.update(meta)
    structured["raw_text"] = raw_text
    return structured


# ── File-format extractors ────────────────────────────────────────


def _parse_pdf(file_path: str) -> tuple[str, dict]:
    """Return (raw_text, metadata) for a PDF file with OCR fallback for scanned PDFs."""
    doc = fitz.open(file_path)
    pages_text: list[str] = []
    has_images = False

    for page in doc:
        txt = page.get_text("text")
        if page.get_images(full=False):
            has_images = True
        if len(txt.split()) < 25:
            try:
                import pytesseract
                from PIL import Image
                import io
                pix = page.get_pixmap(dpi=150)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_txt = pytesseract.image_to_string(img)
                if len(ocr_txt.split()) > len(txt.split()):
                    txt = ocr_txt
            except Exception:
                pass
        pages_text.append(txt)

    meta = {
        "page_count": len(doc),
        "has_images": has_images,
    }
    doc.close()
    raw_text = "\n".join(pages_text)
    return raw_text, meta


def _parse_docx(file_path: str) -> tuple[str, dict]:
    """Return (raw_text, metadata) for a DOCX file."""
    document = docx.Document(file_path)
    lines: list[str] = []

    for para in document.paragraphs:
        if para.text.strip():
            lines.append(para.text)

    # Also extract text from tables (common in DOCX resumes)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    lines.append(cell.text.strip())

    raw_text = "\n".join(lines)
    meta = {
        "page_count": 1,  # DOCX page count is not reliable without rendering
        "has_images": len(document.inline_shapes) > 0,
    }
    return raw_text, meta


def _parse_image(file_path: str) -> tuple[str, dict]:
    """Return (raw_text, metadata) for an image file via OCR."""
    raw_text = ""
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(file_path)
        raw_text = pytesseract.image_to_string(img)
    except Exception:
        pass
    if not raw_text.strip():
        try:
            doc = fitz.open(file_path)
            for page in doc:
                raw_text += page.get_text()
            doc.close()
        except Exception:
            pass
    meta = {
        "page_count": 1,
        "has_images": True,
    }
    return raw_text.strip(), meta


def _parse_txt(file_path: str) -> tuple[str, dict]:
    """Return (raw_text, metadata) for a plain text file."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            raw_text = f.read()
    except Exception:
        raw_text = ""
    meta = {
        "page_count": 1,
        "has_images": False,
    }
    return raw_text.strip(), meta


# ── High-level field extractor ────────────────────────────────────


def _extract_structured(text: str) -> dict:
    """Extract all resume fields from raw text cleanly."""
    exp = _extract_section(
        text,
        ["experience", "employment", "work history", "professional experience",
         "career history", "work experience", "projects", "professional background"],
    )
    has_contact = bool(re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text) or re.search(r"(\+\d{1,3}[\s-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}", text))
    if not exp and has_contact and len(text.split()) >= 120:
        exp = text

    skills = _extract_skills(text)
    if not skills and has_contact and len(text.split()) >= 80:
        _common = ["python", "javascript", "java", "c++", "sql", "react", "node", "aws", "docker",
                   "git", "html", "css", "linux", "agile", "communication", "leadership", "management",
                   "project management", "analysis", "design", "development", "testing", "cloud"]
        skills = [s for s in _common if re.search(r"\b" + re.escape(s) + r"\b", text.lower())]

    return {
        "name": _extract_name(text),
        "email": _extract_email(text),
        "phone": _extract_phone(text),
        "linkedin": _extract_linkedin(text),
        "summary": _extract_section(text, ["summary", "objective", "profile", "about me", "about"]),
        "experience": exp,
        "education": _extract_section(
            text,
            ["education", "academic", "qualification", "degree", "university", "college", "school"],
        ),
        "skills": skills,
        "certifications": _extract_section(
            text,
            ["certification", "certificate", "credential", "license", "accreditation"],
        ),
    }


# ── Individual field extractors ───────────────────────────────────


def _extract_email(text: str) -> Optional[str]:
    pattern = r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"
    m = re.search(pattern, text)
    return m.group() if m else None


def _extract_phone(text: str) -> Optional[str]:
    patterns = [
        r"\+?\d[\d\s\-\(\)\.]{8,14}\d",  # general international
        r"\(?\d{3}\)?[\s\-\.]\d{3}[\s\-\.]\d{4}",  # US formats
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            return m.group().strip()
    return None


def _extract_linkedin(text: str) -> Optional[str]:
    m = re.search(r"linkedin\.com/in/[\w\-]+", text, re.IGNORECASE)
    return m.group() if m else None


def _extract_name(text: str) -> Optional[str]:
    """
    Try spaCy NER first, then fall back to heuristic:
    the first short title-cased line near the top of the document.
    """
    # ── spaCy NER pass ────────────────────────────────────────────
    if _nlp:
        doc = _nlp(text[:600])
        for ent in doc.ents:
            if ent.label_ == "PERSON" and len(ent.text.split()) >= 2:
                return ent.text.strip()

    # ── Heuristic fallback ────────────────────────────────────────
    _skip = {
        "resume", "cv", "curriculum", "vitae", "contact", "profile",
        "page", "references", "available",
    }
    for line in text.split("\n")[:10]:
        line = line.strip()
        words = line.split()
        if 2 <= len(words) <= 4:
            if all(w[0].isupper() for w in words if w.isalpha()):
                if not any(w.lower() in _skip for w in words):
                    return line
    return None


# ── Section extractor ─────────────────────────────────────────────

_ALL_SECTION_KEYWORDS = [
    "experience", "employment", "work history", "professional experience",
    "career history", "work experience",
    "education", "academic", "qualification", "degree",
    "skill", "technical skills", "core competencies",
    "certification", "certificate",
    "summary", "objective", "profile", "about",
    "project", "award", "achievement", "publication",
    "volunteer", "language", "interest", "reference",
]


def _extract_section(text: str, keywords: list[str]) -> str:
    """
    Locate a named section in the resume text and return its content.

    Algorithm:
      1. Scan lines for one that looks like a header matching `keywords`.
      2. Collect subsequent lines until the next recognised section header.
    """
    lines = text.split("\n")
    start = -1

    for i, line in enumerate(lines):
        stripped = line.strip().lower()
        if not stripped:
            continue
        # A "header" line: relatively short and contains our keyword
        if len(stripped) <= 60 and any(kw in stripped for kw in keywords):
            start = i
            break

    if start == -1:
        return ""

    # Determine "other" section headers to stop at
    other_kws = [kw for kw in _ALL_SECTION_KEYWORDS if kw not in keywords]

    body: list[str] = []
    for line in lines[start + 1 :]:
        stripped = line.strip()
        stripped_lower = stripped.lower()
        # Stop at the next section header
        if stripped and len(stripped) <= 60 and any(kw in stripped_lower for kw in other_kws):
            break
        body.append(stripped)

    return "\n".join(body).strip()


def _extract_skills(text: str) -> list[str]:
    """
    Extract skills as a deduplicated list.
    Handles both comma/pipe-separated and bullet-point formats.
    """
    section = _extract_section(
        text,
        ["skill", "technical skills", "core competencies", "expertise",
         "competencies", "tools", "technologies"],
    )
    if not section:
        return []

    skills: list[str] = []
    for line in section.split("\n"):
        line = line.strip()
        if not line:
            continue
        # Split on common delimiters
        parts = re.split(r"[,|•·●▪◦\t]|(?:  +)", line)
        for part in parts:
            skill = re.sub(r"^[\-\*\u2022\s]+", "", part).strip()
            if skill and 2 <= len(skill) <= 60:
                skills.append(skill)

    # Deduplicate preserving order (case-insensitive key)
    seen: set[str] = set()
    unique: list[str] = []
    for s in skills:
        key = s.lower()
        if key not in seen:
            seen.add(key)
            unique.append(s)

    return unique
