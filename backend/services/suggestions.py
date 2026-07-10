"""
AI Content Suggestions — services/suggestions.py

Rule-based heuristic engine that generates actionable resume improvement
suggestions without requiring an external LLM API.

Outputs four suggestion categories:
  action_verbs        – weak verbs found + strong alternatives
  missing_sections    – sections the candidate should add
  content_improvements– general tips (quantification, bullet points, dates)
  priority_fixes      – top 5 most impactful actions (sorted by priority)
"""
from __future__ import annotations

import re

# ── Strong action verbs by category ──────────────────────────────
ACTION_VERB_CATEGORIES: dict[str, list[str]] = {
    "Leadership":    ["Spearheaded", "Orchestrated", "Championed", "Directed", "Pioneered",
                      "Established", "Founded", "Transformed", "Steered", "Catalyzed"],
    "Achievement":   ["Achieved", "Exceeded", "Surpassed", "Delivered", "Accelerated",
                      "Boosted", "Maximized", "Generated", "Drove", "Attained"],
    "Technical":     ["Engineered", "Architected", "Developed", "Implemented", "Automated",
                      "Deployed", "Integrated", "Designed", "Built", "Refactored"],
    "Collaboration": ["Collaborated", "Partnered", "Coordinated", "Mentored", "Facilitated",
                      "Negotiated", "Presented", "Aligned", "Supported", "Liaised"],
    "Analysis":      ["Analyzed", "Researched", "Identified", "Evaluated", "Assessed",
                      "Forecasted", "Modeled", "Synthesized", "Diagnosed", "Benchmarked"],
}

# Flat set for quick lookup
_ALL_STRONG_VERBS: frozenset[str] = frozenset(
    v.lower() for vlist in ACTION_VERB_CATEGORIES.values() for v in vlist
)

# Weak / vague verbs to flag
_WEAK_VERBS: frozenset[str] = frozenset({
    "did", "worked", "was", "were", "made", "helped", "used", "got", "gave",
    "had", "done", "went", "came", "said", "told", "know", "take", "took",
    "saw", "put", "set", "let", "run", "ran", "good", "nice", "tried",
    "assisted", "responsible", "involved", "participated", "handled",
})

# Suggestions for missing sections
_SECTION_TIPS: dict[str, dict] = {
    "linkedin": {
        "section": "LinkedIn URL",
        "suggestion": (
            "Add your LinkedIn profile URL (e.g. linkedin.com/in/yourname). "
            "Recruiters verify backgrounds there before reaching out."
        ),
        "priority": "high",
    },
    "summary": {
        "section": "Professional Summary",
        "suggestion": (
            "Add a 2–3 sentence professional summary at the top highlighting "
            "your title, years of experience, and top 2–3 skills."
        ),
        "priority": "high",
    },
    "certifications": {
        "section": "Certifications",
        "suggestion": (
            "Industry certifications (AWS, PMP, Google Analytics, CFA, etc.) "
            "strongly differentiate candidates. List any you hold."
        ),
        "priority": "medium",
    },
    "metrics": {
        "section": "Quantified Achievements",
        "suggestion": (
            "Quantify your impact: 'increased revenue by 30 %', "
            "'reduced latency by 200 ms', 'managed $2 M budget'. "
            "Numbers make bullets stand out to both ATS and humans."
        ),
        "priority": "high",
    },
}


# ── Public entry point ────────────────────────────────────────────


def generate_suggestions(
    parsed_data: dict,
    ats_issues: list[dict],
    grammar_issues: list[dict],
) -> dict:
    """
    Generate actionable improvement suggestions for the resume.

    Parameters
    ----------
    parsed_data   : dict  Output of services/parser.py
    ats_issues    : list  Issue dicts from services/ats_checker.py
    grammar_issues: list  Issue dicts from services/grammar_checker.py

    Returns
    -------
    dict with keys:
        action_verbs, missing_sections, content_improvements, priority_fixes
    """
    return {
        "action_verbs":         _verb_suggestions(parsed_data),
        "missing_sections":     _missing_section_suggestions(parsed_data),
        "content_improvements": _content_tips(parsed_data),
        "priority_fixes":       _prioritize(ats_issues, grammar_issues, parsed_data),
    }


# ── Individual suggestion generators ─────────────────────────────


def _verb_suggestions(parsed_data: dict) -> dict:
    exp_text = parsed_data.get("experience", "")
    weak_found: list[str] = []

    if exp_text:
        words = re.findall(r"\b[a-z]+\b", exp_text.lower())
        seen: set[str] = set()
        for w in words:
            if w in _WEAK_VERBS and w not in seen:
                weak_found.append(w)
                seen.add(w)

    # Build a flat list of recommended verbs (3 per category)
    recommended: list[str] = []
    for vlist in ACTION_VERB_CATEGORIES.values():
        recommended.extend(vlist[:3])

    return {
        "weak_verbs_found":  weak_found[:10],
        "recommended_verbs": recommended,
        "categories":        ACTION_VERB_CATEGORIES,
    }


def _missing_section_suggestions(parsed_data: dict) -> list[dict]:
    tips: list[dict] = []

    if not parsed_data.get("linkedin"):
        tips.append(_SECTION_TIPS["linkedin"])

    if not parsed_data.get("summary"):
        tips.append(_SECTION_TIPS["summary"])

    if not parsed_data.get("certifications"):
        tips.append(_SECTION_TIPS["certifications"])

    # Check for numeric metrics in experience
    exp = parsed_data.get("experience", "")
    has_metrics = bool(
        re.search(r"\d+\s*%|\$\s*\d|\d+\s*[xX]|\d+\s*(million|billion|thousand|k\b)", exp, re.I)
    )
    if exp and not has_metrics:
        tips.append(_SECTION_TIPS["metrics"])

    return tips


def _content_tips(parsed_data: dict) -> list[str]:
    tips: list[str] = []

    skills = parsed_data.get("skills", [])
    if len(skills) < 5:
        tips.append(
            "Add more skills — aim for 10–15 relevant technical and soft skills. "
            "Match terminology from job descriptions in your target field."
        )

    exp = parsed_data.get("experience", "")
    if exp:
        # Check for bullet points
        bullet_count = len(re.findall(r"[•\-\*\u2022]|\n(?=[A-Z])", exp))
        if bullet_count < 3:
            tips.append(
                "Use bullet points for each responsibility/achievement in your "
                "experience section. ATS systems and recruiters scan bullets, not paragraphs."
            )

        # Check for date ranges
        if not re.search(r"\b(19|20)\d{2}\b", exp):
            tips.append(
                "Add date ranges (Month Year – Month Year) to each work experience entry. "
                "Missing dates are a red flag for ATS systems."
            )

    if not parsed_data.get("name"):
        tips.append(
            "Place your full name at the very top of the resume in a "
            "bold, 18–24 pt font for clear identification."
        )

    return tips


def _prioritize(
    ats_issues: list[dict],
    grammar_issues: list[dict],
    parsed_data: dict,
) -> list[dict]:
    """Return the top 5 highest-impact fixes, sorted by priority."""
    fixes: list[dict] = []

    # Critical ATS issues are priority 1
    for issue in ats_issues:
        if issue.get("severity") == "critical":
            fixes.append({
                "priority": 1,
                "type":     "ats",
                "action":   issue.get("suggestion", issue.get("message", "")),
            })

    # Missing email / name
    if not parsed_data.get("email"):
        fixes.append({
            "priority": 1,
            "type":     "contact",
            "action":   "Add your email address — it is missing from the resume.",
        })
    if not parsed_data.get("name"):
        fixes.append({
            "priority": 1,
            "type":     "contact",
            "action":   "Add your full name clearly at the top of the resume.",
        })

    # High grammar error count
    if len(grammar_issues) > 8:
        fixes.append({
            "priority": 2,
            "type":     "grammar",
            "action":   (
                f"Fix {len(grammar_issues)} grammar/spelling issues — "
                "errors undermine credibility even in an ATS screen."
            ),
        })

    # No professional summary
    if not parsed_data.get("summary"):
        fixes.append({
            "priority": 3,
            "type":     "content",
            "action":   (
                "Add a 2–3 sentence professional summary at the top "
                "to immediately communicate your value proposition."
            ),
        })

    # Warning ATS issues (lower priority)
    for issue in ats_issues:
        if issue.get("severity") == "warning":
            fixes.append({
                "priority": 4,
                "type":     "ats",
                "action":   issue.get("suggestion", issue.get("message", "")),
            })

    fixes.sort(key=lambda x: x["priority"])
    return fixes[:5]
