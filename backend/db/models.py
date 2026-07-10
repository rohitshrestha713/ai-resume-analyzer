"""
SQLAlchemy ORM models for the Resume Analyzer.
"""
import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String, Text, Boolean
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.sql import func

from db.database import Base


class User(Base):
    """Registered user account — holds auth credentials."""

    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Resume(Base):
    """Stores uploaded resumes and their parsed / scored data."""

    __tablename__ = "resumes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    filename = Column(String(255), nullable=False)
    # SHA-256 of raw file bytes — used for deduplication
    file_hash = Column(String(64), nullable=False, index=True, unique=True)
    # Relative path under the /uploads directory
    file_path = Column(String(500))
    file_type = Column(String(10))  # "pdf" or "docx"

    # Structured extraction output from services/parser.py
    parsed_data = Column(JSONB)
    # ATS compatibility result from services/ats_checker.py
    ats_issues = Column(JSONB)
    # Score breakdown from services/scorer.py
    score = Column(JSONB)

    # Optional link to a registered user
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AnalysisJob(Base):
    """
    Stores one analysis run — a resume paired with an optional job description.
    Multiple jobs can reference the same resume (re-analysis with different JDs).
    """

    __tablename__ = "analysis_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resume_id = Column(
        UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    job_description = Column(Text)
    # Output from services/keyword_matcher.py
    keyword_gaps = Column(JSONB)
    # Output from services/grammar_checker.py
    grammar_issues = Column(JSONB)
    # Output from services/suggestions.py
    suggestions = Column(JSONB)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
