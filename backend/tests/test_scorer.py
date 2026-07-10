"""
Unit tests for services/scorer.py and services/keyword_matcher.py

Tests scoring logic, grade mapping, action verb counting,
and keyword matching without any database or file I/O.
"""
import pytest
from services.scorer import (
    _content_score,
    _count_action_verbs,
    _grade,
    calculate_score,
)
from services.keyword_matcher import (
    _cosine_similarity,
    _extract_keywords,
    _has_variant,
    analyze_keyword_match,
)


# ── Grade mapping ─────────────────────────────────────────────────


class TestGrade:
    @pytest.mark.parametrize("score,expected", [
        (95, "A+"),
        (90, "A+"),
        (89, "A"),
        (80, "A"),
        (79, "B+"),
        (70, "B+"),
        (69, "B"),
        (60, "B"),
        (59, "C"),
        (50, "C"),
        (49, "D"),
        (0,  "D"),
    ])
    def test_grade_boundaries(self, score, expected):
        assert _grade(score) == expected


# ── Action verb counting ──────────────────────────────────────────


class TestCountActionVerbs:
    def test_finds_known_verbs(self):
        text = "Developed a new API. Led a team of 5. Optimized the database queries."
        count = _count_action_verbs(text)
        assert count >= 3

    def test_case_insensitive(self):
        text = "DEVELOPED features. Led meetings. Built systems."
        count = _count_action_verbs(text)
        assert count >= 3

    def test_empty_text(self):
        assert _count_action_verbs("") == 0

    def test_no_action_verbs(self):
        text = "Was responsible for things and did some work."
        count = _count_action_verbs(text)
        assert count == 0  # weak verbs not counted


# ── Content scoring ───────────────────────────────────────────────


class TestContentScore:
    def test_complete_resume_scores_high(self):
        parsed = {
            "name":           "Jane Doe",
            "email":          "jane@example.com",
            "phone":          "555-1234",
            "linkedin":       "linkedin.com/in/janedoe",
            "experience":     "Led a team. Developed scalable APIs. Optimized pipelines. Built dashboards.",
            "education":      "B.S. Computer Science, MIT 2018",
            "skills":         ["Python", "Java", "SQL", "Docker", "K8s", "React", "AWS", "GCP", "Git", "CI/CD"],
            "summary":        "Experienced software engineer with 7 years of backend experience.",
            "certifications": "AWS Certified Solutions Architect",
        }
        score = _content_score(parsed)
        assert score >= 70, f"Expected ≥ 70 for complete resume, got {score}"

    def test_empty_resume_scores_zero(self):
        assert _content_score({}) == 0

    def test_partial_resume(self):
        parsed = {
            "name":       "John Smith",
            "email":      "john@test.com",
            "experience": "Did various things.",
            "skills":     ["Python"],
        }
        score = _content_score(parsed)
        assert 0 < score < 100


# ── Full calculate_score ──────────────────────────────────────────


class TestCalculateScore:
    def _sample_parsed(self):
        return {
            "name":       "Test User",
            "email":      "test@test.com",
            "experience": "Developed and led engineering projects. Built APIs.",
            "skills":     ["Python", "SQL", "Docker"],
            "education":  "B.S. Computer Science",
            "raw_text":   "Python SQL Docker engineer lead develop",
        }

    def test_score_range(self):
        parsed = self._sample_parsed()
        ats = {"formatting_score": 80, "issues": []}
        kw  = {"keyword_score": 70, "total_jd_keywords": 10,
               "matched_keywords": ["Python"], "missing_keywords": []}

        result = calculate_score(parsed, ats, kw)
        assert 0 <= result["overall"] <= 100

    def test_all_keys_present(self):
        parsed = self._sample_parsed()
        ats = {"formatting_score": 60, "issues": []}
        kw  = {"keyword_score": 50, "total_jd_keywords": 8,
               "matched_keywords": [], "missing_keywords": []}

        result = calculate_score(parsed, ats, kw)
        assert "overall" in result
        assert "formatting_score" in result
        assert "keyword_score" in result
        assert "content_score" in result
        assert "grade" in result
        assert "breakdown" in result

    def test_no_job_description_uses_two_component_weights(self):
        parsed = self._sample_parsed()
        ats = {"formatting_score": 80, "issues": []}
        kw  = {"keyword_score": 0, "total_jd_keywords": 0,
               "matched_keywords": [], "missing_keywords": []}

        result = calculate_score(parsed, ats, kw)
        # When no JD, keyword breakdown should be None
        assert result["breakdown"]["keyword"] is None

    def test_with_job_description_uses_three_components(self):
        parsed = self._sample_parsed()
        ats = {"formatting_score": 80, "issues": []}
        kw  = {"keyword_score": 75, "total_jd_keywords": 20,
               "matched_keywords": ["Python", "SQL"], "missing_keywords": []}

        result = calculate_score(parsed, ats, kw)
        assert result["breakdown"]["keyword"] is not None
        assert result["breakdown"]["keyword"]["score"] == 75


# ── Keyword matching ──────────────────────────────────────────────


class TestKeywordMatcher:
    def test_empty_job_description(self):
        result = analyze_keyword_match("Some resume text here", "")
        assert result["total_jd_keywords"] == 0
        assert result["keyword_score"] == 0

    def test_perfect_match(self):
        text = "Python Django REST API PostgreSQL Docker"
        result = analyze_keyword_match(text, text)
        assert result["keyword_score"] >= 80

    def test_zero_match(self):
        resume = "cooking baking gardening painting pottery"
        jd = "Python JavaScript machine learning neural network"
        result = analyze_keyword_match(resume, jd)
        assert result["keyword_score"] < 30

    def test_has_variant_stems(self):
        assert _has_variant("develop", {"developing", "developed"})
        assert _has_variant("manage", {"managed", "managing"})
        assert not _has_variant("python", {"java", "golang"})

    def test_cosine_similarity_identical(self):
        text = "machine learning deep learning Python TensorFlow"
        sim = _cosine_similarity(text, text)
        assert sim > 0.99

    def test_cosine_similarity_unrelated(self):
        sim = _cosine_similarity("cooking recipes food", "software engineering python")
        assert sim < 0.2

    def test_extract_keywords_filters_stopwords(self):
        text = "the and or is are with Python Java experience"
        kws = _extract_keywords(text)
        kw_lower = [k.lower() for k in kws]
        assert "the" not in kw_lower
        assert "and" not in kw_lower
        assert "python" in kw_lower

    def test_matched_and_missing_lists(self):
        resume = "Python SQL AWS Docker"
        jd = "Python SQL React Kubernetes Jenkins"
        result = analyze_keyword_match(resume, jd)
        assert len(result["matched_keywords"]) > 0
        assert len(result["missing_keywords"]) > 0
