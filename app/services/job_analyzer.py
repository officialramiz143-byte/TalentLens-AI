
"""
Rule-based job description analyzer for TalentLens AI.

This module extracts structured information from job descriptions.
It does not make hiring decisions or evaluate candidates.
"""

import re

from app.schemas.job import JobDescriptionAnalysis


# Common technical and professional skills.
# Longer names are checked first to avoid partial matches.
KNOWN_SKILLS = [
    "Machine Learning",
    "Power BI",
    "Node.js",
    "JavaScript",
    "TypeScript",
    "PostgreSQL",
    "MySQL",
    "Microsoft Excel",
    "Google Sheets",
    "Data Analysis",
    "Data Analytics",
    "FastAPI",
    "Django",
    "React",
    "Python",
    "Java",
    "C++",
    "C#",
    "SQL",
    "HTML",
    "CSS",
    "AWS",
    "Azure",
    "Docker",
    "Linux",
    "Git",
    "Tableau",
    "Excel",
    "Communication",
    "Problem Solving",
    "Teamwork",
    "Project Management",
    "Cybersecurity",
    "Networking",
]

SKILL_LOOKUP = {skill.lower(): skill for skill in KNOWN_SKILLS}


def clean_text(text: str) -> list[str]:
    """Normalize job description text into non-empty lines."""

    return [
        line.strip()
        for line in text.replace("\r", "\n").splitlines()
        if line.strip()
    ]


def detect_skills(text: str) -> list[str]:
    """Find recognized skills while avoiding duplicate matches."""

    found = []

    for skill in sorted(KNOWN_SKILLS, key=len, reverse=True):
        pattern = (
            r"(?<![A-Za-z0-9])"
            + re.escape(skill)
            + r"(?![A-Za-z0-9])"
        )

        if re.search(pattern, text, re.IGNORECASE):
            found.append(SKILL_LOOKUP[skill.lower()])

    return sorted(set(found), key=str.lower)


def extract_job_title(lines: list[str]) -> str | None:
    """Use the first meaningful line as the job title."""

    for line in lines:
        if line.lower() not in {"job description", "job details"}:
            return line[:150]

    return None


def extract_company(text: str) -> str | None:
    """Extract a company name when explicitly labelled."""

    match = re.search(
        r"(?im)^\s*company\s*:\s*(.+?)\s*$",
        text
    )

    return match.group(1).strip() if match else None


def extract_experience(text: str) -> str | None:
    """
    Extract a stated years-of-experience requirement.

    Supports ranges using hyphens, en dashes, em dashes, or 'to'.
    Preserves the original range so the matching engine can interpret
    its minimum value separately.
    """

    experience_context = (
        r"\s+(?:of\s+)?"
        r"(?:(?:relevant|professional|related)\s+)?"
        r"experience\b"
    )

    range_pattern = (
        r"(?<!\d)"
        r"(\d+\s*(?:-|–|—|to)\s*\d+\s*\+?\s*years?)"
        + r"(?=" + experience_context + r")"
    )

    single_pattern = (
        r"(?<!\d)"
        r"(\d+\s*\+?\s*years?)"
        + r"(?=" + experience_context + r")"
    )

    # Check ranges first to avoid extracting only one side.
    for pattern in (range_pattern, single_pattern):
        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            return re.sub(r"\s+", " ", match.group(1)).strip()

    return None


def extract_education(lines: list[str]) -> list[str]:
    """Extract lines mentioning common education qualifications."""

    education_terms = [
        "bachelor",
        "b.tech",
        "b.e.",
        "b.sc",
        "bca",
        "master",
        "m.tech",
        "m.sc",
        "mca",
        "phd",
        "degree",
        "diploma",
        "graduate",
    ]

    results = []

    for line in lines:
        if any(term in line.lower() for term in education_terms):
            if line not in results:
                results.append(line)

    return results


def extract_responsibilities(lines: list[str]) -> list[str]:
    """Extract bullet points from responsibility-related sections."""

    responsibilities = []
    in_section = False

    responsibility_headings = (
        "responsibilities",
        "key responsibilities",
        "what you will do",
        "what you'll do",
        "role and responsibilities",
        "duties",
    )

    other_headings = (
        "requirements",
        "qualifications",
        "required skills",
        "preferred skills",
        "education",
        "benefits",
        "about the company",
        "company overview",
    )

    for line in lines:
        normalized = line.lower().strip(" :")

        if normalized in responsibility_headings:
            in_section = True
            continue

        if normalized in other_headings:
            in_section = False
            continue

        if in_section:
            item = re.sub(r"^[\s•*▪\-–]+", "", line).strip()

            if item and item not in responsibilities:
                responsibilities.append(item)

    return responsibilities


def extract_candidate_skills(
    lines: list[str],
    full_text: str
) -> tuple[list[str], list[str]]:
    """
    Separate skills mentioned in preferred sections from other skills.

    Skills not explicitly labelled preferred are treated as required
    for this initial rule-based version.
    """

    preferred_text = []
    required_text = []
    current_section = "required"

    preferred_headings = (
        "preferred skills",
        "preferred qualifications",
        "nice to have",
        "good to have",
        "bonus skills",
    )

    required_headings = (
        "required skills",
        "requirements",
        "technical skills",
        "qualifications",
        "what we're looking for",
        "what we are looking for",
    )

    for line in lines:
        normalized = line.lower().strip(" :")

        if normalized in preferred_headings:
            current_section = "preferred"
            continue

        if normalized in required_headings:
            current_section = "required"
            continue

        if normalized in {
            "responsibilities",
            "key responsibilities",
            "what you will do",
            "what you'll do",
            "duties",
        }:
            current_section = "other"
            continue

        if current_section == "preferred":
            preferred_text.append(line)
        elif current_section == "required":
            required_text.append(line)

    all_skills = detect_skills(full_text)
    preferred_skills = detect_skills("\n".join(preferred_text))
    required_skills = detect_skills("\n".join(required_text))

    # A skill explicitly listed as preferred should not also be required.
    required_skills = [
        skill for skill in required_skills
        if skill not in preferred_skills
    ]

    # Include recognized skills mentioned outside labelled skill sections.
    unclassified_skills = [
        skill for skill in all_skills
        if skill not in preferred_skills
        and skill not in required_skills
    ]

    required_skills.extend(unclassified_skills)

    return (
        sorted(set(required_skills), key=str.lower),
        sorted(set(preferred_skills), key=str.lower),
    )


def analyze_job_description(text: str) -> JobDescriptionAnalysis:
    """Convert raw job description text into a structured analysis."""

    if not isinstance(text, str) or len(text.strip()) < 30:
        raise ValueError(
            "Job description must contain at least 30 characters."
        )

    lines = clean_text(text)

    required_skills, preferred_skills = extract_candidate_skills(
        lines,
        text
    )

    all_skills = sorted(
        set(required_skills + preferred_skills),
        key=str.lower
    )

    return JobDescriptionAnalysis(
        job_title=extract_job_title(lines),
        company=extract_company(text),
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        minimum_experience=extract_experience(text),
        education_requirements=extract_education(lines),
        responsibilities=extract_responsibilities(lines),
        keywords=all_skills,
    )

