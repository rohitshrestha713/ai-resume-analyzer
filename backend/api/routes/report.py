"""
Report Download Route — api/routes/report.py

GET /api/report/{resume_id}
  Generates and streams a PDF analysis report.
  Uses the latest AnalysisJob for keyword / grammar / suggestion data.
"""
from __future__ import annotations

import io
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.database import get_db
from db.models import AnalysisJob, Resume
from services.report_generator import generate_pdf_report

router = APIRouter()


@router.get("/report/{resume_id}")
async def download_report(
    resume_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate and stream a branded PDF report for the given resume.

    The report includes score breakdown, ATS issues, keyword gaps,
    grammar issues, and improvement suggestions.
    """
    # ── Validate ID ───────────────────────────────────────────────
    try:
        resume_uuid = uuid.UUID(resume_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid resume ID format.")

    # ── Fetch resume ──────────────────────────────────────────────
    resume = (
        await db.execute(select(Resume).where(Resume.id == resume_uuid))
    ).scalar_one_or_none()

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    # ── Fetch latest analysis job ──────────────────────────────────
    job = (
        await db.execute(
            select(AnalysisJob)
            .where(AnalysisJob.resume_id == resume_uuid)
            .order_by(AnalysisJob.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    # ── Generate PDF ──────────────────────────────────────────────
    try:
        pdf_bytes = generate_pdf_report(
            parsed_data=resume.parsed_data or {},
            score=resume.score or {},
            ats_result=resume.ats_issues or {},
            keyword_result=job.keyword_gaps   if job else {},
            grammar_result=job.grammar_issues if job else {},
            suggestions=job.suggestions       if job else {},
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate PDF report: {exc}",
        )

    filename = f"resume_analysis_{resume_uuid}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "Content-Length": str(len(pdf_bytes)),
        },
    )
