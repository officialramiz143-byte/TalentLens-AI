
"""
Tests for the explainable resume-to-job matching engine.

These tests cover:
- Skill matching
- Experience scoring
- Employment date parsing
- Overlapping employment periods
- Ongoing employment
- Education matching
- Component weights
- Hiring disclaimer
"""

from datetime import date

from app.schemas.candidate import (
    CandidateProfile,
    Education,
    Experience,
    Project,
)
from app.schemas.job import JobDescriptionAnalysis
from app.services.matching_engine import (
    calculate_match,
    merge_experience_periods,
    parse_duration_months,
    parse_experience_period,
)


def make_candidate():
    """Create a consistent candidate fixture for matching tests."""

    return CandidateProfile(
        name="Test Candidate",
        skills=["Python", "SQL"],
        education=[
            Education(
                degree="Bachelor of Information Technology",
                institution="Test College",
                year="2021-2024",
            )
        ],
        experience=[
            Experience(
                job_title="Python Developer Intern",
                company="Test Company",
                duration="August 2025 - October 2025",
                responsibilities=[
                    "Develop Python applications",
                    "Build APIs",
                ],
            )
        ],
        projects=[
            Project(
                name="Test Project",
                description="A sample Python project",
                technologies=["Python", "SQL"],
            )
        ],
    )


def make_job():
    """Create a sample job description for matching tests."""

    return JobDescriptionAnalysis(
        job_title="Python Developer",
        required_skills=["Python", "SQL"],
        preferred_skills=["Docker"],
        minimum_experience="2 years",
        education_requirements=["Bachelor's degree"],
        responsibilities=[
            "Develop Python applications",
            "Build APIs",
        ],
    )


# ---------------------------------------------------------
# Original matching tests
# ---------------------------------------------------------


def test_matching_returns_valid_score():
    result = calculate_match(make_candidate(), make_job())

    assert 0 <= result.overall_score <= 100
    assert result.match_level in ["Strong", "Moderate", "Limited"]


def test_required_skills_are_matched():
    result = calculate_match(make_candidate(), make_job())

    assert result.skill_details.matched_required == ["Python", "SQL"]
    assert result.skill_details.missing_required == []


def test_missing_preferred_skill_is_reported():
    result = calculate_match(make_candidate(), make_job())

    assert result.skill_details.missing_preferred == ["Docker"]


def test_experience_duration_parser():
    assert parse_duration_months(
        "August 2025 - October 2025"
    ) == 3

    assert parse_duration_months("2 years") == 24


def test_experience_score_is_calculated():
    result = calculate_match(make_candidate(), make_job())

    assert result.components["experience"].status == "assessed"
    assert result.components["experience"].score == 12.5


def test_education_is_assessed():
    result = calculate_match(make_candidate(), make_job())

    assert result.components["education"].status == "assessed"
    assert result.components["education"].score == 100


def test_component_weights_total_100():
    result = calculate_match(make_candidate(), make_job())

    total_weight = sum(
        component.weight
        for component in result.components.values()
    )

    assert round(total_weight, 2) == 100


def test_unavailable_categories_are_excluded():
    candidate = CandidateProfile(skills=["Python"])

    job = JobDescriptionAnalysis(
        required_skills=["Python"]
    )

    result = calculate_match(candidate, job)

    assert result.components["experience"].status == "not_assessed"
    assert result.components["education"].status == "not_assessed"
    assert result.components["responsibilities"].status == "not_assessed"
    assert result.components["skills"].weight == 100


def test_candidate_and_job_names_are_preserved():
    result = calculate_match(make_candidate(), make_job())

    assert result.candidate_name == "Test Candidate"
    assert result.job_title == "Python Developer"


def test_hiring_disclaimer_is_present():
    result = calculate_match(make_candidate(), make_job())

    assert "not a hiring decision" in result.disclaimer.lower()


# ---------------------------------------------------------
# New experience calculation tests
# ---------------------------------------------------------


def test_ongoing_employment_uses_current_month():
    """Present employment should include the supplied current month."""

    result = parse_duration_months(
        "December 2025 - Present",
        current_date=date(2026, 12, 2),
    )

    assert result == 13


def test_overlapping_employment_periods_are_not_double_counted():
    """Overlapping dated jobs should count each calendar month once."""

    first_period = parse_experience_period(
        "August 2025 - October 2025"
    )

    second_period = parse_experience_period(
        "September 2025 - November 2025"
    )

    assert first_period is not None
    assert second_period is not None

    total_months = merge_experience_periods([
        first_period,
        second_period,
    ])

    # August, September, October and November = 4 months.
    assert total_months == 4


def test_adjacent_employment_periods_are_merged():
    """Adjacent periods should produce one continuous month count."""

    first_period = parse_experience_period(
        "August 2025 - October 2025"
    )

    second_period = parse_experience_period(
        "November 2025 - December 2025"
    )

    assert first_period is not None
    assert second_period is not None

    total_months = merge_experience_periods([
        first_period,
        second_period,
    ])

    assert total_months == 5


def test_year_only_employment_range_is_approximate():
    """Year-only ranges are treated as January through December."""

    result = parse_duration_months(
        "2023 - 2025",
        current_date=date(2026, 12, 2),
    )

    assert result == 36


def test_invalid_reversed_employment_range_is_rejected():
    """An end date before the start date should not be accepted."""

    result = parse_experience_period(
        "October 2025 - August 2025"
    )

    assert result is None

