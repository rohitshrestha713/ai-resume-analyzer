"""
Keyword & Skill Gap Analyzer — services/keyword_matcher.py

Uses TF-IDF + cosine similarity for semantic matching between
a resume and a job description.  spaCy noun-chunk extraction
enriches the keyword vocabulary when available.

Returns:
  similarity_score   – TF-IDF cosine similarity (0–100)
  matched_keywords   – JD keywords found in the resume
  missing_keywords   – JD keywords absent from the resume
  keyword_score      – 0–100 coverage score used in overall scoring
"""
from __future__ import annotations

import re
from typing import Set

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ── spaCy (optional) ──────────────────────────────────────────────
try:
    import spacy

    _nlp = spacy.load("en_core_web_sm")
except Exception:
    _nlp = None

# ── Stop-words that add no signal ─────────────────────────────────
_STOP: Set[str] = {
    "and", "or", "the", "a", "an", "in", "on", "at", "to", "for",
    "of", "with", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "must", "shall", "can",
    "resume", "experience", "years", "year", "work", "working",
    "team", "role", "position", "job", "company", "organization",
    "business", "responsible", "responsibilities", "including",
    "strong", "excellent", "good", "great", "ability", "skills",
    "knowledge", "understanding", "proficiency", "familiar",
}


# ── Public entry point ────────────────────────────────────────────


def analyze_keyword_match(resume_text: str, job_description: str) -> dict:
    """
    Compare a resume against a job description.

    Parameters
    ----------
    resume_text     : str   Raw text from the parsed resume
    job_description : str   Pasted job description text (may be empty)

    Returns
    -------
    dict with keys:
        similarity_score, matched_keywords, missing_keywords,
        keyword_score, total_jd_keywords, matched_count
    """
    if not job_description.strip():
        return {
            "similarity_score": 0.0,
            "matched_keywords": [],
            "missing_keywords": [],
            "keyword_score": 0,
            "total_jd_keywords": 0,
            "matched_count": 0,
        }

    jd_keywords = _extract_keywords(job_description)
    resume_keywords_lower: Set[str] = {kw.lower() for kw in _extract_keywords(resume_text)}

    matched: list[str] = []
    missing: list[str] = []

    for kw in jd_keywords:
        kw_lower = kw.lower()
        if kw_lower in resume_keywords_lower or _has_variant(kw_lower, resume_keywords_lower):
            matched.append(kw)
        else:
            missing.append(kw)

    similarity = _cosine_similarity(resume_text, job_description)
    total = len(jd_keywords)
    keyword_score = int((len(matched) / total) * 100) if total else 0

    return {
        "similarity_score": round(similarity * 100, 1),
        "matched_keywords": matched[:35],
        "missing_keywords": missing[:35],
        "keyword_score": keyword_score,
        "total_jd_keywords": total,
        "matched_count": len(matched),
    }


# ── Keyword extraction ────────────────────────────────────────────


def _extract_keywords(text: str) -> list[str]:
    """
    Extract meaningful keywords from text using:
      1. Regex tokenisation + stop-word filter
      2. spaCy noun chunks (multi-word phrases like "machine learning")
    """
    # Basic word tokens
    tokens = re.findall(r"\b[a-zA-Z][a-zA-Z0-9+#.\-]*\b", text)
    keywords: list[str] = [
        t for t in tokens
        if len(t) >= 3 and t.lower() not in _STOP and not t.isdigit()
    ]

    # Enrich with spaCy noun chunks
    if _nlp:
        doc = _nlp(text[:5000])  # cap to keep latency low
        for chunk in doc.noun_chunks:
            chunk_text = chunk.text.strip()
            words = chunk_text.split()
            if 2 <= len(words) <= 4:
                lower = chunk_text.lower()
                if not any(sw in lower.split() for sw in _STOP):
                    keywords.append(chunk_text)

    # Deduplicate (case-insensitive), preserving first occurrence
    seen: Set[str] = set()
    unique: list[str] = []
    for kw in keywords:
        if kw.lower() not in seen:
            seen.add(kw.lower())
            unique.append(kw)

    return unique


def _root(w: str) -> str:
    if len(w) <= 3:
        return w
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("es") and len(w) > 4:
        return w[:-2]
    if w.endswith("s") and not w.endswith("ss") and len(w) > 3:
        return w[:-1]
    if w.endswith("ing") and len(w) > 5:
        return w[:-3]
    if w.endswith("ed") and len(w) > 4:
        return w[:-2]
    if w.endswith("e") and len(w) > 3:
        return w[:-1]
    return w


def _has_variant(keyword: str, keyword_set: Set[str]) -> bool:
    """Lightweight stemming: check common morphological variants."""
    kw_root = _root(keyword)
    if len(kw_root) < 3:
        return keyword in keyword_set
    return any(_root(w) == kw_root for w in keyword_set)



def _cosine_similarity(text1: str, text2: str) -> float:
    """TF-IDF cosine similarity between two texts."""
    try:
        vectorizer = TfidfVectorizer(
            max_features=600,
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        matrix = vectorizer.fit_transform([text1, text2])
        score = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
        return float(score)
    except Exception:
        return 0.0
