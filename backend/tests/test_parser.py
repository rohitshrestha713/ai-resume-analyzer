"""
Unit tests for services/parser.py

Tests the pure helper functions that extract structured data from
raw resume text — no file I/O required.
"""
import pytest
from services.parser import (
    _extract_email,
    _extract_linkedin,
    _extract_name,
    _extract_phone,
    _extract_section,
    _extract_skills,
)

# ── Email extraction ──────────────────────────────────────────────


class TestExtractEmail:
    def test_simple_email(self):
        assert _extract_email("Contact: john@example.com") == "john@example.com"

    def test_email_with_subdomains(self):
        assert _extract_email("my.email@test.co.uk") == "my.email@test.co.uk"

    def test_email_with_plus_tag(self):
        assert _extract_email("user+tag@company.org is my email") == "user+tag@company.org"

    def test_no_email_returns_none(self):
        assert _extract_email("No contact info here") is None

    def test_email_at_end_of_line(self):
        result = _extract_email("Name: Jane Doe\nEmail: jane.doe@corp.io")
        assert result == "jane.doe@corp.io"

    def test_uppercase_domain(self):
        result = _extract_email("JOHN@EXAMPLE.COM")
        assert result == "JOHN@EXAMPLE.COM"


# ── Phone extraction ──────────────────────────────────────────────


class TestExtractPhone:
    @pytest.mark.parametrize("phone_str", [
        "555-123-4567",
        "(555) 123-4567",
        "555.123.4567",
        "+1-555-123-4567",
        "+44 20 7946 0958",
        "5551234567",
    ])
    def test_common_formats(self, phone_str):
        result = _extract_phone(f"Phone: {phone_str}")
        assert result is not None, f"Failed to extract: {phone_str!r}"

    def test_no_phone_returns_none(self):
        assert _extract_phone("No phone number here at all.") is None


# ── LinkedIn extraction ───────────────────────────────────────────


class TestExtractLinkedin:
    def test_standard_url(self):
        result = _extract_linkedin("See my profile: linkedin.com/in/john-doe")
        assert result == "linkedin.com/in/john-doe"

    def test_full_https_url(self):
        result = _extract_linkedin("https://www.linkedin.com/in/janedoe123")
        assert result == "linkedin.com/in/janedoe123"

    def test_no_linkedin_returns_none(self):
        assert _extract_linkedin("No social media links") is None


# ── Name extraction ───────────────────────────────────────────────


class TestExtractName:
    def test_two_word_name(self):
        text = "John Smith\njohn@example.com\n\nEXPERIENCE\n..."
        result = _extract_name(text)
        assert result is not None
        # Should contain some form of the name
        assert len(result.split()) >= 1

    def test_skips_resume_keyword(self):
        text = "Resume\nJane Doe\njane@test.com"
        result = _extract_name(text)
        # Should NOT return "Resume" as the name
        if result:
            assert result.lower() != "resume"


# ── Section extraction ────────────────────────────────────────────


SAMPLE_RESUME = """
Jane Smith
jane@example.com
+1 555 987 6543
linkedin.com/in/janesmith

PROFESSIONAL SUMMARY
Experienced software engineer with 8 years in backend systems.

WORK EXPERIENCE
Senior Engineer | Acme Corp | 2019 – Present
  • Led migration of monolith to microservices (reduced latency 40 %)
  • Managed team of 6 engineers

Junior Developer | StartupXYZ | 2016 – 2019
  • Built REST APIs using Python and Django

EDUCATION
B.S. Computer Science | MIT | 2016

SKILLS
Python, Java, Go, PostgreSQL, Docker, Kubernetes, React, AWS, GCP

CERTIFICATIONS
AWS Solutions Architect – Associate (2022)
"""


class TestExtractSection:
    def test_extracts_experience(self):
        section = _extract_section(SAMPLE_RESUME, ["experience", "employment", "work experience"])
        assert "Acme Corp" in section or "Engineer" in section

    def test_extracts_education(self):
        section = _extract_section(SAMPLE_RESUME, ["education"])
        assert "MIT" in section or "Computer Science" in section

    def test_extracts_summary(self):
        section = _extract_section(SAMPLE_RESUME, ["summary", "objective", "profile"])
        assert "engineer" in section.lower() or "software" in section.lower()

    def test_extracts_certifications(self):
        section = _extract_section(SAMPLE_RESUME, ["certification", "certificate"])
        assert "AWS" in section

    def test_missing_section_returns_empty_string(self):
        result = _extract_section(SAMPLE_RESUME, ["publication", "patent"])
        assert result == ""


# ── Skills extraction ─────────────────────────────────────────────


class TestExtractSkills:
    def test_comma_separated(self):
        text = "SKILLS\nPython, Java, SQL, Docker, Kubernetes\n\nEDUCATION"
        skills = _extract_skills(text)
        assert isinstance(skills, list)
        assert len(skills) > 0
        assert "Python" in skills

    def test_deduplication(self):
        text = "SKILLS\nPython, python, PYTHON\n"
        skills = _extract_skills(text)
        lower_skills = [s.lower() for s in skills]
        assert lower_skills.count("python") == 1

    def test_empty_section_returns_empty_list(self):
        skills = _extract_skills("No skills section here")
        assert skills == []

    def test_real_resume_skills(self):
        skills = _extract_skills(SAMPLE_RESUME)
        assert "Python" in skills
        assert "Docker" in skills
        assert "AWS" in skills
