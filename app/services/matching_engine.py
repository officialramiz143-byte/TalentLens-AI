
"""
Explainable resume-to-job matching engine.

This module uses transparent, rule-based scoring.
It does not make hiring decisions.

Experience calculation:
- Supports numeric durations such as "2 years and 6 months".
- Supports month-year ranges such as "August 2025 - October 2025".
- Supports ongoing employment such as "December 2025 - Present".
- Merges overlapping dated employment periods to avoid double counting.
- Treats year-only date ranges as approximate.
"""

import re
from datetime import date

from app.schemas.candidate import CandidateProfile
from app.schemas.job import JobDescriptionAnalysis
from app.schemas.matching import (
    MatchComponent,
    ResumeJobMatchResult,
    SkillMatchDetails,
)


# Relative importance of each matching category.
CATEGORY_WEIGHTS = {
    "skills": 50,
    "experience": 20,
    "education": 15,
    "responsibilities": 15,
}


# Month names used by the experience date parser.
MONTH_PATTERN = (
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|"
    r"may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|"
    r"sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
)

MONTH_NUMBERS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


def normalize(value: str | None) -> str:
    """Normalize text for case-insensitive comparison."""

    if not value:
        return ""

    return re.sub(r"\s+", " ", value.strip().lower())


def compare_skills(candidate, job):
    """Compare candidate skills with required and preferred job skills."""

    candidate_skills = {
        normalize(skill): skill
        for skill in candidate.skills
        if normalize(skill)
    }

    required = job.required_skills
    preferred = job.preferred_skills

    matched_required = [
        skill for skill in required
        if normalize(skill) in candidate_skills
    ]

    missing_required = [
        skill for skill in required
        if normalize(skill) not in candidate_skills
    ]

    matched_preferred = [
        skill for skill in preferred
        if normalize(skill) in candidate_skills
    ]

    missing_preferred = [
        skill for skill in preferred
        if normalize(skill) not in candidate_skills
    ]

    # Required skills contribute 80% and preferred skills 20%
    # when both categories are available.
    if required and preferred:
        required_score = len(matched_required) / len(required) * 80
        preferred_score = len(matched_preferred) / len(preferred) * 20
        score = required_score + preferred_score

    elif required:
        score = len(matched_required) / len(required) * 100

    elif preferred:
        score = len(matched_preferred) / len(preferred) * 100

    else:
        score = None

    details = SkillMatchDetails(
        matched_required=matched_required,
        missing_required=missing_required,
        matched_preferred=matched_preferred,
        missing_preferred=missing_preferred,
    )

    return score, details


def month_index(year: int, month: int) -> int:
    """Convert a year and month into a sortable integer."""

    return year * 12 + month - 1


def parse_experience_period(
    duration: str | None,
    current_date: date | None = None,
) -> tuple[int, int] | None:
    """
    Extract an employment period as inclusive month indexes.

    Examples:
        August 2025 - October 2025
        December 2025 - Present
        2023 - 2025

    Year-only ranges are approximate because exact months
    are not available.
    """

    if not duration:
        return None

    text = normalize(duration)

    if current_date is None:
        current_date = date.today()

    # Match month-year ranges, including ongoing employment.
    month_range = re.search(
        rf"\b({MONTH_PATTERN})\s+(\d{{4}})\s*"
        rf"(?:-|–|to)\s*"
        rf"({MONTH_PATTERN})\s+(\d{{4}})|"
        rf"\b({MONTH_PATTERN})\s+(\d{{4}})\s*"
        rf"(?:-|–|to)\s*(present|current|now)\b",
        text,
    )

    if month_range:
        if month_range.group(1):
            start_month_name = month_range.group(1)
            start_year = int(month_range.group(2))
            end_month_name = month_range.group(3)
            end_year = int(month_range.group(4))

            start_month = MONTH_NUMBERS[start_month_name[:3]]
            end_month = MONTH_NUMBERS[end_month_name[:3]]

        else:
            start_month_name = month_range.group(5)
            start_year = int(month_range.group(6))

            start_month = MONTH_NUMBERS[start_month_name[:3]]
            end_year = current_date.year
            end_month = current_date.month

        start = month_index(start_year, start_month)
        end = month_index(end_year, end_month)

        if end < start:
            return None

        return start, end

    # Year-only ranges are approximate: January through December.
    year_range = re.search(
        r"\b(19\d{2}|20\d{2})\s*-\s*"
        r"(19\d{2}|20\d{2}|present|current|now)\b",
        text,
    )

    if year_range:
        start_year = int(year_range.group(1))
        end_value = year_range.group(2)

        if end_value in ("present", "current", "now"):
            end_year = current_date.year
            end_month = current_date.month
        else:
            end_year = int(end_value)
            end_month = 12

        if end_year < start_year:
            return None

        return (
            month_index(start_year, 1),
            month_index(end_year, end_month),
        )

    return None


def parse_duration_months(
    duration: str | None,
    current_date: date | None = None,
) -> int | None:
    """Convert a written work duration into an approximate month count."""

    if not duration:
        return None

    text = normalize(duration)

    # Handle numeric durations such as 2 years and 6 months.
    years = re.search(r"(\d+)\s*(?:years?|yrs?)", text)
    months = re.search(r"(\d+)\s*(?:months?|mos?)", text)

    if years or months:
        total = 0

        if years:
            total += int(years.group(1)) * 12

        if months:
            total += int(months.group(1))

        return total

    # Handle dated employment periods.
    period = parse_experience_period(text, current_date)

    if period is None:
        return None

    start, end = period

    return end - start + 1


def merge_experience_periods(
    periods: list[tuple[int, int]],
) -> int:
    """
    Merge overlapping or adjacent employment periods.

    This prevents the same calendar months from being counted twice.
    """

    if not periods:
        return 0

    sorted_periods = sorted(periods)

    merged = []

    current_start, current_end = sorted_periods[0]

    for start, end in sorted_periods[1:]:
        if start <= current_end + 1:
            current_end = max(current_end, end)

        else:
            merged.append((current_start, current_end))
            current_start, current_end = start, end

    merged.append((current_start, current_end))

    return sum(
        end - start + 1
        for start, end in merged
    )


def required_experience_months(value: str | None) -> int | None:
    """
    Convert a job's minimum experience requirement into months.

    For ranges such as 1-3 years, use the lower bound because
    it represents the minimum stated requirement.
    """

    if not value:
        return None

    text = normalize(value)

    if any(
        term in text
        for term in ("fresher", "no experience", "entry level")
    ):
        return 0

    # Handle ranges before parsing individual durations.
    range_match = re.search(
        r"\b(\d+)\s*(?:-|–|—|to)\s*(\d+)\s*\+?\s*years?\b",
        text,
    )

    if range_match:
        minimum_years = int(range_match.group(1))
        maximum_years = int(range_match.group(2))

        if minimum_years > maximum_years:
            return None

        return minimum_years * 12

    return parse_duration_months(text)

def compare_experience(candidate, job):
    """Compare candidate experience with the job requirement."""

    required_months = required_experience_months(
        job.minimum_experience
    )

    if required_months is None:
        return None, "not_assessed", (
            "The job description does not specify a parseable "
            "minimum experience requirement."
        )

    dated_periods = []
    standalone_months = []

    for experience in candidate.experience:
        duration = experience.duration

        period = parse_experience_period(duration)

        if period is not None:
            dated_periods.append(period)

        else:
            months = parse_duration_months(duration)

            if months is not None:
                standalone_months.append(months)

    if not dated_periods and not standalone_months:
        return None, "not_assessed", (
            "No parseable work experience duration was found "
            "in the candidate profile."
        )

    # Merge dated periods to prevent overlapping jobs from
    # counting the same calendar months more than once.
    dated_months = merge_experience_periods(dated_periods)

    # Standalone durations are added because their dates are unknown.
    # They cannot reliably be checked for overlap with dated periods.
    total_months = dated_months + sum(standalone_months)

    if required_months == 0:
        score = 100

    elif total_months >= required_months:
        score = 100

    else:
        score = total_months / required_months * 100

    explanation = (
        f"The profile contains approximately {total_months} "
        f"recorded experience months. The job requires "
        f"{required_months} months. Overlapping dated periods "
        "are counted only once. Standalone durations are added "
        "separately because their dates are unknown."
    )

    return score, "assessed", explanation


def education_level(value: str | None) -> int | None:
    """Estimate a broad education level from a degree description."""

    text = normalize(value)

    if not text:
        return None

    if any(term in text for term in ("phd", "doctorate", "doctoral")):
        return 5

    if any(term in text for term in (
        "master", "m.sc", "m.com", "mba", "mca", "m.tech"
    )):
        return 4

    if any(term in text for term in (
        "bachelor", "b.sc", "b.com", "b.a.", "b.tech",
        "b.e.", "bca", "bba", "bachelor of"
    )):
        return 3

    if any(term in text for term in ("diploma", "polytechnic")):
        return 2

    if any(term in text for term in (
        "intermediate", "12th", "higher secondary",
        "high school", "matriculation", "10th"
    )):
        return 1

    return None


def compare_education(
    candidate,
    job,
    current_date: date | None = None,
):
    """
    Compare completed education levels.

    Qualifications that appear to be ongoing or have ambiguous
    completion dates are not treated as completed degrees.
    """

    if current_date is None:
        current_date = date.today()

    if not job.education_requirements:
        return None, "not_assessed", (
            "The job description does not specify an education requirement."
        )

    if not candidate.education:
        return None, "not_assessed", (
            "No education details were found in the candidate profile."
        )

    required_levels = [
        education_level(requirement)
        for requirement in job.education_requirements
    ]

    required_levels = [
        level for level in required_levels if level is not None
    ]

    if not required_levels:
        return None, "not_assessed", (
            "Education requirements could not be interpreted reliably."
        )

    completed_levels = []
    ongoing_levels = []
    uncertain_records = []

    for item in candidate.education:
        level = education_level(item.degree)

        if level is None:
            continue

        year_text = normalize(item.year)

        if not year_text:
            uncertain_records.append(item.degree)
            continue

        year_match = re.search(
            r"\b(19|20)\d{2}\b",
            year_text,
        )

        if not year_match:
            uncertain_records.append(item.degree)
            continue

        years = [
            int(value)
            for value in re.findall(r"\b(?:19|20)\d{2}\b", year_text)
        ]

        if not years:
            uncertain_records.append(item.degree)
            continue

        end_year = years[-1]

        if "present" in year_text or "expected" in year_text:
            ongoing_levels.append(level)

        elif end_year > current_date.year:
            ongoing_levels.append(level)

        else:
            completed_levels.append(level)

    highest_required = max(required_levels)

    if completed_levels:
        highest_candidate = max(completed_levels)

        if highest_candidate >= highest_required:
            return 100, "assessed", (
                "The candidate has a recorded completed qualification "
                "that meets or exceeds the broad education level "
                "identified in the job. Subject equivalence is not verified."
            )

        score = highest_candidate / highest_required * 100

        return score, "assessed", (
            "The candidate's highest recorded completed education level "
            "is below the broad education level identified in the job."
        )

    if ongoing_levels:
        return None, "not_assessed", (
            "The candidate has a qualification that appears to be ongoing. "
            "It is not counted as a completed qualification for this "
            "education requirement."
        )

    if uncertain_records:
        return None, "not_assessed", (
            "Education records were found, but their completion status "
            "could not be established from the available dates."
        )

    return None, "not_assessed", (
        "No education qualification with a reliably identifiable "
        "completion status could be assessed."
    )

# Common words excluded from basic responsibility comparisons.
STOP_WORDS = {
    "and", "the", "for", "with", "from", "this", "that",
    "are", "was", "were", "will", "have", "has", "had",
    "you", "your", "our", "their", "they", "them",
    "into", "using", "use", "work", "working",
    "ability", "able", "responsible", "responsibilities",
    "experience", "knowledge", "good", "strong",
    "support", "required", "preferred",
}


def responsibility_keywords(text: str) -> set[str]:
    """Extract meaningful words for basic responsibility comparison."""

    words = re.findall(r"[a-zA-Z0-9+#.]+", normalize(text))

    return {
        word for word in words
        if len(word) > 2 and word not in STOP_WORDS
    }


def compare_responsibilities(candidate, job):
    """Compare job responsibilities with experience and project descriptions."""

    job_text = " ".join(job.responsibilities)

    if not job_text.strip():
        return None, "not_assessed", (
            "No responsibilities were identified in the job description."
        )

    candidate_text_parts = []

    for experience in candidate.experience:
        candidate_text_parts.extend(experience.responsibilities)

        if experience.job_title:
            candidate_text_parts.append(experience.job_title)

    for project in candidate.projects:
        if project.name:
            candidate_text_parts.append(project.name)

        if project.description:
            candidate_text_parts.append(project.description)

        candidate_text_parts.extend(project.technologies)

    candidate_text = " ".join(candidate_text_parts)

    job_words = responsibility_keywords(job_text)
    candidate_words = responsibility_keywords(candidate_text)

    if not job_words or not candidate_words:
        return None, "not_assessed", (
            "There is not enough responsibility or project text "
            "to perform a comparison."
        )

    matched_words = job_words.intersection(candidate_words)
    score = len(matched_words) / len(job_words) * 100

    explanation = (
        f"Approximately {len(matched_words)} of {len(job_words)} "
        "meaningful job-responsibility keywords were found in "
        "the candidate's experience and project descriptions. "
        "This is a basic keyword comparison, not semantic understanding."
    )

    return score, "assessed", explanation


def calculate_match(
    candidate: CandidateProfile,
    job: JobDescriptionAnalysis,
) -> ResumeJobMatchResult:
    """Calculate an explainable resume-to-job matching score."""

    skill_score, skill_details = compare_skills(candidate, job)

    experience_score, experience_status, experience_explanation = (
        compare_experience(candidate, job)
    )

    education_score, education_status, education_explanation = (
        compare_education(candidate, job)
    )

    responsibility_score, responsibility_status, responsibility_explanation = (
        compare_responsibilities(candidate, job)
    )

    raw_scores = {
        "skills": skill_score,
        "experience": experience_score,
        "education": education_score,
        "responsibilities": responsibility_score,
    }

    explanations = {
        "skills": (
            "Skill score uses exact, case-insensitive matching. "
            "Required skills receive 80% of this category's score "
            "when preferred skills are also present."
        ),
        "experience": experience_explanation,
        "education": education_explanation,
        "responsibilities": responsibility_explanation,
    }

    statuses = {
        "skills": "assessed" if skill_score is not None else "not_assessed",
        "experience": experience_status,
        "education": education_status,
        "responsibilities": responsibility_status,
    }

    available_weight = sum(
        CATEGORY_WEIGHTS[name]
        for name, score in raw_scores.items()
        if score is not None
    )

    components = {}

    for name, weight in CATEGORY_WEIGHTS.items():
        score = raw_scores[name]

        if score is None or available_weight == 0:
            effective_weight = 0
        else:
            effective_weight = weight / available_weight * 100

        components[name] = MatchComponent(
            score=round(score, 2) if score is not None else None,
            weight=round(effective_weight, 2),
            status=statuses[name],
            explanation=explanations[name],
        )

    if available_weight == 0:
        overall_score = 0.0
        match_level = "Not assessed"
        explanation = (
            "There is not enough comparable information to calculate "
            "a meaningful matching score."
        )

    else:
        overall_score = sum(
            (raw_scores[name] or 0) * CATEGORY_WEIGHTS[name]
            for name in CATEGORY_WEIGHTS
            if raw_scores[name] is not None
        ) / available_weight

        overall_score = round(overall_score, 2)

        if overall_score >= 80:
            match_level = "Strong"

        elif overall_score >= 60:
            match_level = "Moderate"

        else:
            match_level = "Limited"

        explanation = (
            "The overall score is calculated from the assessed "
            "categories only. Unavailable categories are excluded "
            "and the remaining category weights are normalized."
        )

    return ResumeJobMatchResult(
        candidate_name=candidate.name,
        job_title=job.job_title,
        overall_score=overall_score,
        match_level=match_level,
        skill_details=skill_details,
        components=components,
        explanation=explanation,
    )

