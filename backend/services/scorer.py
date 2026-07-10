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


def _is_valid_resume_doc(parsed_data: dict) -> bool:
    """Determine if extracted text actually represents a resume vs random image/text."""
    raw = parsed_data.get("raw_text", "")
    words = re.findall(r"\b[a-z]+\b", raw.lower())
    if len(words) < 25:
        return False

    non_resume_indicators = [
        "falconcloud", "profile information", "current subscription", "cloud simulation hours",
        "terms of service", "privacy policy", "invite a friend", "billing", "cancel save",
        "changes saved", "create account", "password", "sign in", "sign up", "login", "logout",
        "cookie policy", "this is to certify", "certificate of completion", "virtual internship certificate",
        "has successfully completed", "duality ai"
    ]
    non_resume_hits = sum(1 for ind in non_resume_indicators if ind in raw.lower())
    if non_resume_hits >= 2:
        return False

    has_email = bool(parsed_data.get("email") or re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", raw))
    has_phone = bool(parsed_data.get("phone") or re.search(r"(\+\d{1,3}[\s-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}", raw))
    has_contact_keyword = any(k in raw.lower() for k in ["linkedin.com", "github.com", "portfolio", "curriculum vitae"])
    has_contact = has_email or has_phone or has_contact_keyword or bool(parsed_data.get("linkedin"))

    headers = [
        "experience", "education", "skills", "employment", "work history", "career history",
        "professional background", "projects", "qualifications", "certifications", "publications",
        "achievements", "work experience"
    ]
    header_count = sum(1 for h in headers if re.search(r"\b" + re.escape(h) + r"\b", raw.lower()))

    domain_terms = [
        "university", "college", "school", "degree", "bachelor", "master", "phd", "b.s", "b.a", "m.s", "mba",
        "gpa", "graduated", "major", "intern", "internship", "developer", "engineer", "analyst", "manager",
        "director", "consultant", "specialist", "coordinator", "technologies", "tools", "frameworks",
        "certified", "certification", "responsible", "achieved", "developed", "managed", "led", "designed",
        "implemented", "orchestrated", "streamlined", "optimized", "collaborated", "spearheaded", "built",
        "delivered", "executed", "present", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026"
    ]
    domain_score = sum(1 for t in domain_terms if re.search(r"\b" + re.escape(t) + r"\b", raw.lower()))

    if has_contact and header_count >= 2:
        return True
    if has_contact and header_count >= 1 and domain_score >= 3:
        return True
    if header_count >= 2 and domain_score >= 4:
        return True
    if domain_score >= 8 and header_count >= 1:
        return True

    return False


def calculate_score(
    parsed_data: dict,
    ats_result: dict,
    keyword_result: dict,
) -> dict:
    """Compute the weighted overall resume score."""
    if not _is_valid_resume_doc(parsed_data) or ats_result.get("formatting_score", 0) == 0 or any(i.get("type") == "invalid_resume_document" for i in ats_result.get("issues", [])):
        has_jd = keyword_result.get("total_jd_keywords", 0) > 0
        return {
            "overall":          0,
            "formatting_score": 0,
            "keyword_score":    0,
            "content_score":    0,
            "grade":            "F",
            "breakdown":        {
                "formatting": {"score": 0, "weight": 0.30 if has_jd else 0.40},
                "keyword":    {"score": 0, "weight": 0.40} if has_jd else None,
                "content":    {"score": 0, "weight": 0.30 if has_jd else 0.60},
            },
        }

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

    overall = max(10, min(100, overall))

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
    """Score content quality on a 0–100 scale based on completeness, verbs, and skills."""
    raw = parsed.get("raw_text", "")
    word_count = len(raw.split())
    if word_count < 50:
        return 15

    score = 40 if word_count >= 120 else 25

    if parsed.get("name"): score += 8
    if parsed.get("email"): score += 8
    if parsed.get("phone"): score += 7
    if parsed.get("linkedin"): score += 5
    if parsed.get("education"): score += 10
    if parsed.get("experience"): score += 12

    exp = parsed.get("experience", "") or raw
    verb_count = _count_action_verbs(exp)
    score += min(10, verb_count * 2)

    skills = parsed.get("skills", [])
    score += min(10, len(skills) * 2)

    return min(98, max(10, score))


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
