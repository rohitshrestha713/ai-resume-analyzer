"""
Auth Routes — api/routes/auth.py

POST /api/auth/register   — Create new account
POST /api/auth/login      — Returns JWT access token
GET  /api/auth/me         — Returns current user profile
GET  /api/auth/history    — Returns all past resume analyses for the user
"""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from db.database import get_db
from db.models import AnalysisJob, Resume, User

router = APIRouter()

# ── JWT & Password Helpers ────────────────────────────────────────────
SECRET_KEY = os.getenv("JWT_SECRET", "resumeai-super-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 30  # 30 days


def _hash_password(password: str) -> str:
    import bcrypt
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def _verify_password(plain: str, hashed: str) -> bool:
    import bcrypt
    try:
        return bcrypt.checkpw(plain.encode('utf-8'), hashed.encode('utf-8'))
    except Exception:
        return False


def _create_token(user_id: str, email: str) -> str:
    from jose import jwt
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def _decode_token(token: str) -> dict:
    from jose import jwt, JWTError
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token.")


# ── Dependency: get current user from Bearer token ────────────────────
async def get_current_user(
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = None,
) -> Optional[User]:
    """Extract and validate JWT from Authorization header. Returns None if not logged in."""
    from fastapi import Header
    return None  # handled inline in routes for optional auth


async def require_auth(token: str, db: AsyncSession) -> User:
    """Decode JWT and return the User, raising 401 if invalid."""
    payload = _decode_token(token)
    user_uuid = uuid.UUID(payload["sub"])
    user = (
        await db.execute(select(User).where(User.id == user_uuid))
    ).scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive.")
    return user


# ── Request / Response Schemas ────────────────────────────────────────
class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    full_name: str


# ── Routes ────────────────────────────────────────────────────────────

@router.post("/auth/register", response_model=TokenResponse, tags=["Auth"])
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Create a new user account and return a JWT token."""
    # Check if email already taken
    existing = (
        await db.execute(select(User).where(User.email == req.email.lower().strip()))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")

    user = User(
        email=req.email.lower().strip(),
        hashed_password=_hash_password(req.password),
        full_name=req.full_name.strip() or None,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = _create_token(str(user.id), user.email)
    return TokenResponse(
        access_token=token,
        user_id=str(user.id),
        email=user.email,
        full_name=user.full_name or "",
    )


@router.post("/auth/login", response_model=TokenResponse, tags=["Auth"])
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate and return a JWT token."""
    user = (
        await db.execute(select(User).where(User.email == req.email.lower().strip()))
    ).scalar_one_or_none()

    if not user or not _verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated.")

    token = _create_token(str(user.id), user.email)
    return TokenResponse(
        access_token=token,
        user_id=str(user.id),
        email=user.email,
        full_name=user.full_name or "",
    )


@router.get("/auth/me", tags=["Auth"])
async def get_me(authorization: str = Header(None), db: AsyncSession = Depends(get_db)):
    """Return the authenticated user's profile."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header.")
    token = authorization.replace("Bearer ", "").replace("bearer ", "")
    user = await require_auth(token, db)
    return {
        "user_id": str(user.id),
        "email": user.email,
        "full_name": user.full_name or "",
        "member_since": user.created_at.isoformat(),
    }


@router.get("/auth/history", tags=["Auth"])
async def get_history(authorization: str = Header(None), db: AsyncSession = Depends(get_db)):
    """Return all past resume analyses linked to the authenticated user."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header.")
    token = authorization.replace("Bearer ", "").replace("bearer ", "")
    user = await require_auth(token, db)

    # Fetch all resumes belonging to this user (most recent first)
    resumes = (
        await db.execute(
            select(Resume)
            .where(Resume.user_id == user.id)
            .order_by(Resume.created_at.desc())
            .limit(50)
        )
    ).scalars().all()

    history = []
    for resume in resumes:
        # Get the latest analysis job for each resume
        job = (
            await db.execute(
                select(AnalysisJob)
                .where(AnalysisJob.resume_id == resume.id)
                .order_by(AnalysisJob.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

        history.append({
            "resume_id": str(resume.id),
            "filename": resume.filename,
            "score": resume.score,
            "analyzed_at": resume.created_at.isoformat(),
            "job_description_snippet": (job.job_description or "")[:80] + "..." if job and job.job_description else None,
            "keyword_score": job.keyword_gaps.get("similarity_score") if job and job.keyword_gaps else None,
        })

    return {"user_id": str(user.id), "total": len(history), "history": history}


@router.delete("/auth/history/{resume_id}", tags=["Auth"])
async def delete_history(
    resume_id: str,
    authorization: str = Header(None),
    db: AsyncSession = Depends(get_db)
):
    """Delete a specific resume and its analysis jobs from history."""
    try:
        resume_uuid = uuid.UUID(resume_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid resume_id format.")

    resume = (
        await db.execute(select(Resume).where(Resume.id == resume_uuid))
    ).scalar_one_or_none()

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    # Check user ownership if valid token is present
    if authorization and authorization.replace("Bearer ", "").replace("bearer ", "").strip() not in ("", "null", "undefined"):
        token = authorization.replace("Bearer ", "").replace("bearer ", "").strip()
        try:
            user = await require_auth(token, db)
            if resume.user_id and resume.user_id != user.id:
                raise HTTPException(status_code=403, detail="You do not have permission to delete this resume.")
        except HTTPException as e:
            if resume.user_id is not None:
                raise e

    # Delete associated analysis jobs
    await db.execute(delete(AnalysisJob).where(AnalysisJob.resume_id == resume_uuid))
    # Delete the resume record
    await db.delete(resume)
    await db.commit()

    # Try deleting the physical file
    try:
        if resume.stored_path and os.path.exists(resume.stored_path):
            os.remove(resume.stored_path)
    except Exception:
        pass

    return {"status": "deleted", "resume_id": resume_id}

