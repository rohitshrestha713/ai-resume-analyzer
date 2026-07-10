# AI Resume Analyzer · MADE BY MEDOX

A state-of-the-art, full-stack AI-powered resume analyzer and Progressive Web App (**PWA**), **MADE BY MEDOX**. Upload a PDF or DOCX resume to instantly receive:

- **✨ Executive ATS Compatibility Audit** — detect layout traps, tables, multi-column risks, images, and missing headers
- **📊 Keyword Gap Analysis** — paste any job description to uncover semantic keyword gaps via TF-IDF & spaCy NLP
- **✍️ Offline Grammar & Tone Check** — powered by LanguageTool (offline Java engine)
- **🎯 0–100 Multi-Axis Resume Score** — detailed letter-graded breakdown across formatting, keyword matching, and content
- **💡 AI Action Item Suggestions** — action verb enhancements, quantification recommendations, and priority fixes
- **📲 Native PWA / Android App Support** — install directly onto your Android phone's Home Screen without Play Store limits
- **📱 100% Mobile Responsive Layout** — perfectly symmetrical square icons (`aspect-ratio: 1/1`), zero cut-offs, and hardware back-button (`popstate`) navigation guards
- **📥 Branded PDF Report Download** — instant browser inline preview & downloadable executive PDF report

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14 (App Router) + Tailwind CSS |
| Backend | FastAPI + Uvicorn (Python 3.11) |
| PDF parsing | PyMuPDF (fitz) |
| DOCX parsing | python-docx |
| NLP | spaCy `en_core_web_sm` + TF-IDF cosine similarity |
| Grammar | language_tool_python (offline LanguageTool JAR) |
| PDF reports | ReportLab |
| Database | PostgreSQL 16 + SQLAlchemy (async) |
| Container | Docker Compose |

---

## Quick Start (recommended — Docker)

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- Ports **3000**, **8000**, **5432** free

### 1. Clone / download the project

```bash
git clone <your-repo-url>
cd ai-resume-analyzer
```

### 2. Copy environment file

```bash
cp .env.example .env
```

No changes needed for local development. Edit `DB_PASSWORD` if you want a custom password.

### 3. Start everything

```bash
docker compose up --build
```

> **First run takes 5–10 minutes** — the backend image downloads:
> - Python wheels (~600 MB)
> - spaCy `en_core_web_sm` model (~12 MB)
> - LanguageTool Java JAR (~200 MB)
>
> Subsequent starts are fast (layers cached).

### 4. Open the app

| Service | URL |
|---|---|
| 🌐 Frontend | http://localhost:3000 |
| ⚡ API docs | http://localhost:8000/docs |
| 🩺 Health check | http://localhost:8000/health |

---

## Environment Variables

Copy `.env.example` to `.env` and adjust if needed:

| Variable | Default | Description |
|---|---|---|
| `DB_PASSWORD` | `postgres` | PostgreSQL password |
| `DATABASE_URL` | *(auto-set)* | Full asyncpg connection string |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | CORS origin(s), comma-separated |
| `MAX_FILE_SIZE_MB` | `5` | Max upload size in MB |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend URL (seen by the **browser**) |

---

## Running Without Docker (manual setup)

### Backend

```bash
# Prerequisites: Python 3.11+, PostgreSQL running on localhost:5432
cd backend

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python -m spacy download en_core_web_sm

# Create database
createdb resume_analyzer

# Set env vars (Windows PowerShell)
$env:DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/resume_analyzer"
$env:ALLOWED_ORIGINS = "http://localhost:3000"

uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend

```bash
cd frontend
npm install
# Set API URL
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
npm run dev
```

---

## Running Tests

```bash
docker compose exec backend python -m pytest tests/ -v
```

Or locally (from `backend/` with the venv active):

```bash
pytest tests/ -v
```

Test coverage:
- `tests/test_parser.py` — email, phone, LinkedIn, name, section, skills extraction
- `tests/test_scorer.py` — grade mapping, action verbs, content score, keyword matching

---

## Project Structure

```
ai-resume-analyzer/
├── docker-compose.yml
├── .env.example
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── main.py                        # FastAPI app + CORS + lifespan
│   ├── db/
│   │   ├── database.py                # Async engine + session factory
│   │   └── models.py                  # Resume + AnalysisJob ORM models
│   ├── services/
│   │   ├── parser.py                  # PDF/DOCX text extraction
│   │   ├── ats_checker.py             # ATS compatibility checks
│   │   ├── keyword_matcher.py         # TF-IDF keyword gap analysis
│   │   ├── scorer.py                  # Weighted 0–100 score
│   │   ├── grammar_checker.py         # LanguageTool wrapper
│   │   ├── suggestions.py             # Rule-based content suggestions
│   │   └── report_generator.py        # ReportLab PDF report
│   ├── api/routes/
│   │   ├── upload.py                  # POST /api/upload
│   │   ├── analyze.py                 # POST /api/analyze, GET /api/results/{id}
│   │   └── report.py                  # GET /api/report/{id}
│   └── tests/
│       ├── test_parser.py
│       └── test_scorer.py
│
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── tailwind.config.js
    └── src/
        ├── app/
        │   ├── layout.tsx             # Root layout + metadata + Toaster
        │   ├── page.tsx               # Main page (state machine)
        │   └── globals.css            # Design tokens + Tailwind base
        ├── components/
        │   ├── UploadZone.tsx         # Drag-and-drop file picker
        │   ├── AnalysisProgress.tsx   # Step-by-step progress indicator
        │   ├── ResultsDashboard.tsx   # Full results view
        │   ├── ScoreRing.tsx          # Animated SVG score ring
        │   ├── SectionCard.tsx        # Collapsible accordion card
        │   └── ErrorBoundary.tsx      # React error boundary
        └── lib/
            ├── api.ts                 # Typed API client (axios)
            └── types.ts               # TypeScript interfaces
```

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Liveness check |
| `POST` | `/api/upload` | Upload PDF/DOCX; returns `resume_id` + initial parse |
| `POST` | `/api/analyze` | Full analysis with optional job description |
| `GET` | `/api/results/{resume_id}` | Fetch stored analysis results |
| `GET` | `/api/report/{resume_id}` | Download PDF analysis report |

Interactive API docs: **http://localhost:8000/docs**

---

## Scoring Algorithm

| Component | Weight (with JD) | Weight (no JD) |
|---|---|---|
| Formatting / ATS | 30 % | 40 % |
| Keyword match | 40 % | — |
| Content quality | 30 % | 60 % |

**Content quality** sub-scores: presence of name, email, phone, LinkedIn, summary, experience (+ action verb bonus), education, skills count, certifications.

**ATS deductions**: −15 pts per critical issue (multi-column, tables, no email), −5 pts per warning (images, special chars).

---

## Notes & Known Limitations

- **Scanned PDFs** (image-only) will parse with very little text — the tool shows a clear error and suggestion to use a text-based PDF.
- **LanguageTool** starts a Java subprocess on first request; this can take 3–5 s the first time (pre-warmed in Docker image).
- **Grammar checking** times out after 15 s and degrades gracefully — the rest of the analysis still works.
- **Recruiter mode** (bulk resume ranking) is scaffolded but not yet implemented. The data model supports it.

---

## License & Credits

**AI Resume Analyzer · MADE BY MEDOX**  
Licensed under MIT — free to use, extend, and deploy. Designed and engineered with state-of-the-art PWA and mobile layout excellence by **Medox**.
