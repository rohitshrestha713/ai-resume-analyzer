FROM python:3.11-slim

# ── System dependencies ───────────────────────────────────────────
# - gcc/g++             : compiles some Python C extensions
# - default-jre-headless: required by language_tool_python (LanguageTool JAR)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    default-jre-headless \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ── Python dependencies ───────────────────────────────────────────
# Copy requirements first so Docker caches this layer unless requirements change
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ── spaCy model ───────────────────────────────────────────────────
# en_core_web_sm (~12 MB) — used for NER (name extraction, entity recognition)
RUN python -m spacy download en_core_web_sm

# ── Pre-warm LanguageTool (downloads ~200 MB JAR) ─────────────────
# Write a small helper script to avoid Docker misreading inline Python as instructions
COPY prewarm_lt.py /tmp/prewarm_lt.py
RUN python /tmp/prewarm_lt.py || true

# ── Copy source code ──────────────────────────────────────────────
# In development, this is overridden by the volume mount in docker-compose
COPY . .

# Create uploads directory
RUN mkdir -p uploads

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
