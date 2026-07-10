"""
AI Resume Analyzer — FastAPI Application Entry Point
"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db.database import create_tables
from api.routes import upload, analyze, report, auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run startup/shutdown tasks."""
    # Ensure DB tables exist
    await create_tables()
    # Ensure uploads directory exists
    os.makedirs("uploads", exist_ok=True)
    yield
    # Shutdown: close LanguageTool JVM if it was started
    try:
        from services.grammar_checker import shutdown_tool
        shutdown_tool()
    except Exception:
        pass


app = FastAPI(
    title="AI Resume Analyzer",
    description=(
        "Analyze resumes for ATS compatibility, keyword gaps, grammar issues, "
        "and download a detailed PDF report."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ────────────────────────────────────────────────────────────────────
app.include_router(upload.router, prefix="/api", tags=["Upload"])
app.include_router(analyze.router, prefix="/api", tags=["Analyze"])
app.include_router(report.router, prefix="/api", tags=["Report"])
app.include_router(auth.router, prefix="/api", tags=["Auth"])


@app.get("/health", tags=["Health"])
async def health_check():
    """Liveness probe — returns 200 when the service is ready."""
    return {"status": "ok", "version": "1.0.0"}


@app.get("/", tags=["UI"])
@app.get("/index.html", tags=["UI"])
async def serve_ui():
    """Serve the standalone executive HTML/CSS application."""
    from fastapi.responses import FileResponse
    return FileResponse("index.html")


@app.get("/manifest.json", tags=["PWA"])
async def serve_manifest():
    """Serve PWA Web App Manifest for Android install support."""
    from fastapi.responses import FileResponse
    return FileResponse("manifest.json", media_type="application/manifest+json")


@app.get("/sw.js", tags=["PWA"])
async def serve_service_worker():
    """Serve the PWA service worker for offline caching."""
    from fastapi.responses import FileResponse
    return FileResponse("sw.js", media_type="application/javascript")


@app.get("/icon-512.png", tags=["PWA"])
async def serve_icon():
    """Serve the PWA app icon."""
    from fastapi.responses import FileResponse
    return FileResponse("icon-512.png", media_type="image/png")

