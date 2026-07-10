"""
ATS Compatibility Checker — services/ats_checker.py

Detects common resume issues that trip up Applicant Tracking Systems:
  • Images / photos embedded in the file
  • Multi-column / side-by-side layout (PDF only)
  • Tables or text boxes (PDF only)
  • Missing standard section headers
  • Missing contact information
  • Non-ASCII / decorative characters
  • Resume too short (possible scan) or too long
"""
from __future__ import annotations

import re

import fitz  # PyMuPDF


# ── Public entry point ────────────────────────────────────────────


def check_ats_compatibility(
    file_path: str,
    file_type: str,
    parsed_data: dict,
) -> dict:
    """
    Run all ATS checks and return a combined result.

    Returns
    -------
    dict with keys:
        issues          : list of issue dicts (type, severity, message, suggestion)
        formatting_score: int 0–100
        total_issues    : int
    """
    issues: list[dict] = []

    if file_type == "pdf":
        issues.extend(_check_pdf_layout(file_path))

    issues.extend(_check_missing_sections(parsed_data))
    issues.extend(_check_contact_completeness(parsed_data))
    issues.extend(_check_content_quality(parsed_data))

    # Deduct per issue; critical = 15 pts, warning = 5 pts
    deduction = sum(15 if i["severity"] == "critical" else 5 for i in issues)
    formatting_score = max(0, 100 - deduction)

    return {
        "issues": issues,
        "formatting_score": formatting_score,
        "total_issues": len(issues),
    }


# ── PDF layout checks ─────────────────────────────────────────────


def _check_pdf_layout(file_path: str) -> list[dict]:
    issues: list[dict] = []
    try:
        doc = fitz.open(file_path)

        for page_num, page in enumerate(doc, start=1):
            # ── Images ─────────────────────────────────────────
            images = page.get_images(full=False)
            if images:
                issues.append({
                    "type": "images_detected",
                    "severity": "warning",
                    "message": (
                        f"Page {page_num}: {len(images)} embedded image(s) found. "
                        "Most ATS systems cannot parse images."
                    ),
                    "suggestion": (
                        "Remove photos, logos, and decorative images. "
                        "Use plain text and standard bullet points instead."
                    ),
                })

            # ── Multi-column layout ─────────────────────────────
            blocks = page.get_text("dict").get("blocks", [])
            text_blocks = [b for b in blocks if b.get("type") == 0 and b.get("lines")]
            if len(text_blocks) >= 3:
                x_coords = [b["bbox"][0] for b in text_blocks]
                x_range = max(x_coords) - min(x_coords)
                page_width = page.rect.width
                if x_range > page_width * 0.30:
                    issues.append({
                        "type": "multi_column_layout",
                        "severity": "critical",
                        "message": (
                            f"Page {page_num}: Multi-column layout detected. "
                            "ATS parsers read left-to-right across the full page, "
                            "which scrambles two-column resumes."
                        ),
                        "suggestion": (
                            "Reformat to a single-column layout. "
                            "Place sidebar content (skills, contact) below the main body."
                        ),
                    })
                    break  # only flag once

            # ── Tables / text boxes ─────────────────────────────
            drawings = page.get_drawings()
            rect_shapes = [
                d for d in drawings
                if d.get("type") in ("f", "fs") or (d.get("rect") and d.get("width", 0) > 0)
            ]
            if len(rect_shapes) > 8:
                issues.append({
                    "type": "table_or_textbox",
                    "severity": "critical",
                    "message": (
                        f"Page {page_num}: Table borders or text boxes detected "
                        f"({len(rect_shapes)} shapes). ATS systems often misread tables."
                    ),
                    "suggestion": (
                        "Replace tables with plain bullet-point lists. "
                        "Remove text boxes and inline shapes."
                    ),
                })

        doc.close()

    except Exception as exc:
        issues.append({
            "type": "pdf_parse_warning",
            "severity": "warning",
            "message": f"Could not fully inspect PDF structure: {exc}",
            "suggestion": (
                "Ensure your resume is a native (not scanned) PDF. "
                "Re-export from Word or Google Docs if necessary."
            ),
        })

    return issues


# ── Section / contact checks ──────────────────────────────────────


def _check_missing_sections(parsed_data: dict) -> list[dict]:
    issues: list[dict] = []

    if not parsed_data.get("experience"):
        issues.append({
            "type": "missing_experience",
            "severity": "critical",
            "message": "Work experience section not detected or not clearly labeled.",
            "suggestion": (
                "Add a section titled 'Work Experience' or 'Professional Experience' "
                "with clear employer names and dates."
            ),
        })

    if not parsed_data.get("education"):
        issues.append({
            "type": "missing_education",
            "severity": "warning",
            "message": "Education section not found.",
            "suggestion": (
                "Add an 'Education' section listing your degrees, "
                "institutions, and graduation years."
            ),
        })

    if not parsed_data.get("skills"):
        issues.append({
            "type": "missing_skills",
            "severity": "warning",
            "message": "Skills section not detected or is empty.",
            "suggestion": (
                "Add a dedicated 'Skills' section listing "
                "10–15 relevant technical and soft skills."
            ),
        })

    return issues


def _check_contact_completeness(parsed_data: dict) -> list[dict]:
    issues: list[dict] = []

    if not parsed_data.get("name"):
        issues.append({
            "type": "missing_name",
            "severity": "critical",
            "message": "Candidate name could not be identified.",
            "suggestion": (
                "Place your full name at the very top of the resume "
                "in a larger font size (18–24 pt)."
            ),
        })

    if not parsed_data.get("email"):
        issues.append({
            "type": "missing_email",
            "severity": "critical",
            "message": "Email address not found.",
            "suggestion": (
                "Add a professional email address to the header / contact section."
            ),
        })

    if not parsed_data.get("phone"):
        issues.append({
            "type": "missing_phone",
            "severity": "warning",
            "message": "Phone number not found.",
            "suggestion": "Include a phone number in the contact section.",
        })

    return issues


def _check_content_quality(parsed_data: dict) -> list[dict]:
    issues: list[dict] = []
    raw = parsed_data.get("raw_text", "")

    # Non-ASCII / decorative characters
    non_ascii = re.findall(r"[^\x00-\x7F]", raw)
    if len(non_ascii) > 25:
        issues.append({
            "type": "special_characters",
            "severity": "warning",
            "message": (
                f"{len(non_ascii)} non-standard characters detected "
                "(decorative bullets, smart quotes, etc.)."
            ),
            "suggestion": (
                "Replace decorative symbols with standard ASCII characters "
                "(hyphens, straight quotes). Use plain Unicode bullet • if needed."
            ),
        })

    # Word count sanity
    word_count = len(raw.split())
    if word_count < 80:
        issues.append({
            "type": "too_short",
            "severity": "critical",
            "message": (
                f"Only {word_count} words extracted. "
                "This may be a scanned image or corrupted file."
            ),
            "suggestion": (
                "Ensure your resume is a text-based PDF (not a scan). "
                "Re-export from Word or Google Docs."
            ),
        })
    elif word_count > 1600:
        issues.append({
            "type": "too_long",
            "severity": "warning",
            "message": f"Resume is {word_count} words — consider condensing to 1–2 pages.",
            "suggestion": (
                "Keep the resume to 300–700 words (1–2 pages). "
                "Remove outdated jobs and irrelevant details."
            ),
        })

    return issues
