"""
Automated tests for TalentLens AI job description analysis.
"""

import pytest

from app.services.job_analyzer import analyze_job_description


SAMPLE_JOB = """
Python Developer
Company: Example Technologies

Requirements:
Bachelor's degree in Computer Science or Information Technology.
Minimum 2 years of relevant experience.
Strong knowledge of Python, SQL, and FastAPI.
Good communication and problem solving skills.

Preferred Skills:
Docker and AWS.

Responsibilities:
- Develop and maintain backend applications.
- Build and maintain REST APIs.
- Work with databases and development teams.
"""


def test_extracts_job_title_and_company():
    result = analyze_job_description(SAMPLE_JOB)

    assert result.job_title == "Python Developer"
    assert result.company == "Example Technologies"


def test_extracts_required_skills():
    result = analyze_job_description(SAMPLE_JOB)

    assert "Python" in result.required_skills
    assert "SQL" in result.required_skills
    assert "FastAPI" in result.required_skills


def test_extracts_preferred_skills():
    result = analyze_job_description(SAMPLE_JOB)

    assert "Docker" in result.preferred_skills
    assert "AWS" in result.preferred_skills


def test_preferred_skills_are_not_required():
    result = analyze_job_description(SAMPLE_JOB)

    assert "Docker" not in result.required_skills
    assert "AWS" not in result.required_skills


def test_extracts_experience():
    result = analyze_job_description(SAMPLE_JOB)

    assert result.minimum_experience == "2 years"


def test_extracts_education():
    result = analyze_job_description(SAMPLE_JOB)

    assert any(
        "Bachelor" in item
        for item in result.education_requirements
    )


def test_extracts_responsibilities():
    result = analyze_job_description(SAMPLE_JOB)

    assert len(result.responsibilities) == 3
    assert any(
        "backend applications" in item
        for item in result.responsibilities
    )


def test_extracts_keywords():
    result = analyze_job_description(SAMPLE_JOB)

    assert "Python" in result.keywords
    assert "SQL" in result.keywords
    assert "Docker" in result.keywords


def test_rejects_short_job_description():
    with pytest.raises(ValueError):
        analyze_job_description("Python developer")


def test_does_not_invent_company():
    text = """
    Software Developer

    Requirements:
    Python and SQL knowledge.
    Minimum 1 year of experience.
    """

    result = analyze_job_description(text)

    assert result.company is None
def test_extracts_experience_range_with_en_dash():
    text = """
    Website Developer

    Requirements:
    1–3 years of relevant experience.
    Knowledge of Python and SQL.
    """

    result = analyze_job_description(text)

    assert result.minimum_experience == "1–3 years"


def test_extracts_experience_range_with_hyphen():
    text = """
    Python Developer

    Requirements:
    2-4 years of experience.
    Strong Python skills required.
    """

    result = analyze_job_description(text)

    assert result.minimum_experience == "2-4 years"


def test_extracts_experience_range_with_to():
    text = """
    Software Developer

    Requirements:
    1 to 3 years of relevant experience.
    Knowledge of Java.
    """

    result = analyze_job_description(text)

    assert result.minimum_experience == "1 to 3 years"


def test_extracts_single_minimum_experience():
    text = """
    Backend Developer

    Requirements:
    Minimum 2 years of relevant experience.
    Python and SQL knowledge required.
    """

    result = analyze_job_description(text)

    assert result.minimum_experience == "2 years"


def test_returns_none_when_experience_is_not_specified():
    text = """
    Junior Developer

    Requirements:
    Python and SQL knowledge.
    A bachelor's degree is preferred.
    """

    result = analyze_job_description(text)

    assert result.minimum_experience is None
