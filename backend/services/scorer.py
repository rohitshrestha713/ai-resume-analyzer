"""
Resume Scorer — services/scorer.py

Calculates an overall 0–100 resume score with a three-part breakdown:

  Formatting score  (from ATS checker)           30 % weight
  Keyword score     (from keyword matcher)        40 % weight  ← only when JD provided
  Content score     (internal quality analysis)   30 % weight

When no job description is provided the weights shift:
  Formatting 40 %  |  Content 60 %  (keyword section hidden in UI)
"""
from __future__ import annotations

import re

# ── Strong action verbs — resume best-practice list ───────────────
_ACTION_VERBS: frozenset[str] = frozenset({
    "achieved", "accelerated", "accomplished", "architected", "automated",
    "built", "championed", "collaborated", "coordinated", "created",
    "delivered", "deployed", "designed", "developed", "directed", "drove",
    "enhanced", "engineered", "established", "executed", "exceeded",
    "facilitated", "founded", "generated", "implemented", "improved",
    "increased", "integrated", "launched", "led", "maintained",
    "managed", "mentored", "migrated", "modeled", "negotiated",
    "optimized", "orchestrated", "oversaw", "pioneered", "produced",
    "reduced", "refactored", "resolved", "scaled", "spearheaded",
    "streamlined", "surpassed", "trained", "transformed", "upgraded",
})


# ── Public entry point ────────────────────────────────────────────


def calculate_score(
    parsed_data: dict,
    ats_result: dict,
    keyword_result: dict,
) -> dict:
    """
    Compute the weighted overall resume score.

    Parameters
    ----------
    parsed_data    : dict  Output of services/parser.py
    ats_result     : dict  Output of services/ats_checker.py
    keyword_result : dict  Output of services/keyword_matcher.py

    Returns
    -------
    dict with keys:
        overall, formatting_score, content_score, keyword_score,
        grade, breakdown
    """
    formatting_score: int = ats_result.get("formatting_score", 70)
    keyword_score: int = keyword_result.get("keyword_score", 0)
    content_score: int = _content_score(parsed_data)

    has_jd = keyword_result.get("total_jd_keywords", 0) > 0

    if has_jd:
        overall = int(
            formatting_score * 0.30
            + keyword_score * 0.40
            + content_score * 0.30
        )
        breakdown = {
            "formatting": {"score": formatting_score, "weight": 0.30},
            "keyword":    {"score": keyword_score,    "weight": 0.40},
            "content":    {"score": content_score,    "weight": 0.30},
        }
    else:
        overall = int(formatting_score * 0.40 + content_score * 0.60)
        breakdown = {
            "formatting": {"score": formatting_score, "weight": 0.40},
            "keyword":    None,
            "content":    {"score": content_score,    "weight": 0.60},
        }

    overall = max(0, min(100, overall))

    return {
        "overall":          overall,
        "formatting_score": formatting_score,
        "keyword_score":    keyword_score,
        "content_score":    content_score,
        "grade":            _grade(overall),
        "breakdown":        breakdown,
    }


# ── Content quality scoring ───────────────────────────────────────


def _content_score(parsed: dict) -> int:
    """
    Score content quality on a 0–100 scale based on:
      • Presence of key sections (name, email, phone, linkedin,
        experience, education, skills, summary, certifications)
      • Use of strong action verbs in the experience section
      • Number of listed skills
    """
    score = 0
    ceiling = 0

    def _add(pts: int, condition: bool) -> None:
        nonlocal score, ceiling
        ceiling += pts
        if condition:
            score += pts

    _add(10, bool(parsed.get("name")))
    _add(10, bool(parsed.get("email")))
    _add(5,  bool(parsed.get("phone")))
    _add(5,  bool(parsed.get("linkedin")))
    _add(5,  bool(parsed.get("summary")))
    _add(5,  bool(parsed.get("certifications")))

    # Education
    _add(15, bool(parsed.get("education")))

    # Experience — base presence + action verb bonus
    exp = parsed.get("experience", "")
    _add(20, bool(exp))
    if exp:
        verb_count = _count_action_verbs(exp)
        verb_pts = min(10, verb_count * 2)
        ceiling += 10
        score += verb_pts

    # Skills — up to 15 points (1 pt per skill, max 15)
    skills = parsed.get("skills", [])
    skill_pts = min(15, len(skills))
    ceiling += 15
    score += skill_pts

    return int((score / ceiling) * 100) if ceiling else 0


def _count_action_verbs(text: str) -> int:
    words = re.findall(r"\b[a-z]+\b", text.lower())
    return sum(1 for w in words if w in _ACTION_VERBS)


def _grade(score: int) -> str:
    if score >= 90: return "A+"
    if score >= 80: return "A"
    if score >= 70: return "B+"
    if score >= 60: return "B"
    if score >= 50: return "C"
    return "D"
