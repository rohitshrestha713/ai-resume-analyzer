"""
Analyze & Results Routes — api/routes/analyze.py

POST /api/analyze
  Full analysis pass: keyword gap + grammar + suggestions + updated score.

GET /api/results/{resume_id}
  Fetch stored analysis results (latest AnalysisJob for the resume).
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.database import get_db
from db.models import AnalysisJob, Resume
from services.grammar_checker import check_grammar
from services.keyword_matcher import analyze_keyword_match
from services.scorer import calculate_score
from services.suggestions import generate_suggestions

router = APIRouter()


# ── Request schema ────────────────────────────────────────────────


class AnalyzeRequest(BaseModel):
    resume_id: str
    job_description: str = ""


# ── Helpers ───────────────────────────────────────────────────────


def _parse_uuid(value: str, field: str = "ID") -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid {field} format.")


# ── Routes ────────────────────────────────────────────────────────


@router.post("/analyze")
async def analyze_resume(
    req: AnalyzeRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Run full analysis for a previously uploaded resume.

    Accepts an optional job description to enable keyword gap analysis.
    Stores the results as an AnalysisJob linked to the resume.
    """
    resume_uuid = _parse_uuid(req.resume_id, "resume_id")

    resume = (
        await db.execute(select(Resume).where(Resume.id == resume_uuid))
    ).scalar_one_or_none()

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="Resume not found. Please upload the file first.",
        )

    parsed_data: dict = resume.parsed_data or {}
    raw_text: str = parsed_data.get("raw_text", "")
    ats_result: dict = resume.ats_issues or {}

    # ── Keyword matching ──────────────────────────────────────────
    try:
        keyword_result = analyze_keyword_match(raw_text, req.job_description)
    except Exception as exc:
        keyword_result = {
            "similarity_score": 0.0,
            "matched_keywords": [],
            "missing_keywords": [],
            "keyword_score": 0,
            "total_jd_keywords": 0,
            "matched_count": 0,
            "error": str(exc),
        }

    # ── Grammar check ─────────────────────────────────────────────
    try:
        grammar_result = check_grammar(raw_text)
    except Exception as exc:
        grammar_result = {"issues": [], "issue_count": 0, "error": str(exc)}

    # ── Score (updated with JD keyword result) ─────────────────────
    score = calculate_score(parsed_data, ats_result, keyword_result)

    # ── Suggestions ───────────────────────────────────────────────
    suggestions = generate_suggestions(
        parsed_data,
        ats_result.get("issues", []),
        grammar_result.get("issues", []),
    )

    # ── Persist analysis job ──────────────────────────────────────
    resume.score = score  # update score with keyword weight included
    job = AnalysisJob(
        resume_id=resume.id,
        job_description=req.job_description or None,
        keyword_gaps=keyword_result,
        grammar_issues=grammar_result,
        suggestions=suggestions,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    return {
        "resume_id":        str(resume.id),
        "job_id":           str(job.id),
        "parsed_data":      parsed_data,
        "ats_issues":       ats_result,
        "keyword_analysis": keyword_result,
        "grammar":          grammar_result,
        "score":            score,
        "suggestions":      suggestions,
    }


@router.get("/results/{resume_id}")
async def get_results(
    resume_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Return the latest stored analysis result for a resume."""
    resume_uuid = _parse_uuid(resume_id, "resume_id")

    resume = (
        await db.execute(select(Resume).where(Resume.id == resume_uuid))
    ).scalar_one_or_none()

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    # Latest analysis job (if any)
    job = (
        await db.execute(
            select(AnalysisJob)
            .where(AnalysisJob.resume_id == resume_uuid)
            .order_by(AnalysisJob.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    return {
        "resume_id":        str(resume.id),
        "filename":         resume.filename,
        "parsed_data":      resume.parsed_data,
        "ats_issues":       resume.ats_issues,
        "score":            resume.score,
        "keyword_analysis": job.keyword_gaps     if job else None,
        "grammar":          job.grammar_issues   if job else None,
        "suggestions":      job.suggestions      if job else None,
        "job_description":  job.job_description  if job else None,
    }
