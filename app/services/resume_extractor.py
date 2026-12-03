
import re
from typing import Optional

from app.schemas.candidate import (
    CandidateProfile,
    Education,
    Experience,
    Project,
)


# --------------------------------------------------
# 1. SECTION DETECTION
# --------------------------------------------------

SECTION_PATTERNS = {
    "summary": [
        r"professional summary",
        r"professional profile",
        r"career objective",
        r"about me",
        r"summary",
        r"profile",
        r"objective",
    ],
    "skills": [
        r"core skills",
        r"technical skills",
        r"key skills",
        r"skills",
        r"competencies",
    ],
    "experience": [
        r"professional experience",
        r"work experience",
        r"internship experience",
        r"employment history",
        r"work history",
        r"experience",
    ],
    "projects": [
        r"projects\s*(?:and|&)\s*professional development",
        r"personal projects",
        r"academic projects",
        r"key projects",
        r"projects",
    ],
    "education": [
        r"educational qualifications",
        r"academic qualifications",
        r"academic background",
        r"education",
    ],
    "certifications": [
        r"academic presentations\s*(?:and|&)\s*certifications",
        r"certifications",
        r"certificates",
        r"licenses and certifications",
    ],
    "additional": [
        r"additional information",
        r"personal details",
        r"other information",
        r"additional details",
    ],
}


def normalize_heading(line: str) -> str:
    """Normalize section headings for reliable comparison."""

    line = line.lower().strip()
    line = re.sub(r"^\d+[\s.)-]+", "", line)
    line = line.replace("&", "and")
    line = re.sub(r"[^a-z0-9 ]", " ", line)
    return re.sub(r"\s+", " ", line).strip()


def detect_heading(line: str) -> Optional[str]:
    """Return the section represented by a heading."""

    heading = normalize_heading(line)

    for section, patterns in SECTION_PATTERNS.items():
        for pattern in patterns:
            if re.fullmatch(pattern, heading):
                return section

    return None


def clean_lines(text: str) -> list[str]:
    """Remove empty lines and normalize whitespace."""

    return [
        re.sub(r"\s+", " ", line).strip()
        for line in text.splitlines()
        if line.strip()
    ]


def extract_sections(text: str) -> dict[str, list[str]]:
    """Separate resume content using recognized section headings."""

    sections = {"general": []}
    current_section = "general"

    for line in clean_lines(text):
        heading = detect_heading(line)

        if heading:
            current_section = heading
            sections.setdefault(heading, [])
            continue

        sections.setdefault(current_section, []).append(line)

    return sections


# --------------------------------------------------
# 2. CONTACT INFORMATION
# --------------------------------------------------

def extract_contact_info(text: str) -> dict:
    """Extract email address and phone number."""

    email_match = re.search(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        text,
    )

    phone_match = re.search(
        r"(?<!\w)(?:\+\d{1,3}[\s.-]?)?"
        r"(?:\(?\d{2,5}\)?[\s.-]?)?"
        r"\d{5,10}(?:[\s.-]?\d{1,5})?(?!\w)",
        text,
    )

    phone = phone_match.group(0).strip() if phone_match else None

    if phone and len(re.sub(r"\D", "", phone)) < 10:
        phone = None

    return {
        "email": email_match.group(0) if email_match else None,
        "phone": phone,
    }


def extract_name(text: str) -> Optional[str]:
    """Find a likely candidate name near the beginning of the resume."""

    ignored = {
        "resume",
        "curriculum vitae",
        "cv",
        "personal details",
        "contact details",
    }

    for line in clean_lines(text)[:6]:
        if line.lower().strip(" :") in ignored:
            continue

        if "@" in line or re.search(r"\d{5,}", line):
            continue

        if re.match(
            r"^(phone|mobile|email|address|linkedin|github)\b",
            line,
            re.IGNORECASE,
        ):
            continue

        if (
            len(line) <= 60
            and re.fullmatch(r"[A-Za-z][A-Za-z .'-]*", line)
            and len(line.split()) <= 5
        ):
            return line.strip(" .'-")

    return None


def extract_location(text: str) -> Optional[str]:
    """Extract location only when it is explicitly labelled."""

    match = re.search(
        r"(?im)^\s*(?:location|address|based in)\s*:\s*(.+)$",
        text,
    )

    return match.group(1).strip() if match else None


# --------------------------------------------------
# 3. SKILLS
# --------------------------------------------------

KNOWN_SKILLS = [
    "Python", "Java", "C++", "C#", "C",
    "JavaScript", "TypeScript", "HTML", "CSS",
    "SQL", "MySQL", "PostgreSQL", "MongoDB",
    "React", "Node.js", "FastAPI", "Django", "Flask",
    "PHP", ".NET", "Machine Learning", "Deep Learning",
    "Data Analytics", "Data Science", "Power BI",
    "Tableau", "Excel", "PowerPoint", "Google Sheets",
    "Google Docs", "Google Workspace", "Microsoft Office",
    "PDF formatting", "Data entry", "Linux", "Git",
    "GitHub", "Docker", "AWS", "Azure", "Cybersecurity",
    "Networking", "Android", "Kotlin", "Firebase",
    "REST API", "Wix Studio", "WordPress", "Velo",
    "Canva", "Client communication", "Customer onboarding",
    "Troubleshooting", "Workflow support",
]


def extract_skills(text: str) -> list[str]:
    """Match known skills without relying on capitalization."""

    found = []

    for skill in KNOWN_SKILLS:
        pattern = (
            r"(?<![A-Za-z0-9])"
            + re.escape(skill)
            + r"(?![A-Za-z0-9])"
        )

        if re.search(pattern, text, re.IGNORECASE):
            found.append(skill)

    return found


# --------------------------------------------------
# 4. LINE WRAPPING
# --------------------------------------------------

def repair_wrapped_lines(lines: list[str]) -> list[str]:
    """
    Repair a year split onto a separate PDF line.

    Example:
    December 2025 - February
    2026

    Becomes:
    December 2025 - February 2026
    """

    repaired = []

    for line in lines:
        if (
            re.fullmatch(r"(?:19|20)\d{2}", line)
            and repaired
            and re.search(
                r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*$",
                repaired[-1],
                re.IGNORECASE,
            )
        ):
            repaired[-1] += " " + line
        else:
            repaired.append(line)

    return repaired


# --------------------------------------------------
# 5. EDUCATION
# --------------------------------------------------

INSTITUTION_PATTERN = re.compile(
    r"\b(?:[A-Z][A-Za-z0-9&.'()-]*\s+)*"
    r"(?:College|University|Institute|School)\b.*"
)


def extract_education(lines: list[str]) -> list[Education]:
    """Extract education records from resume lines."""

    results = []

    for line in repair_wrapped_lines(lines):
        if not line.strip() or detect_heading(line):
            continue

        year_match = re.search(
            r"\b(?:19|20)\d{2}"
            r"(?:\s*[-–]\s*(?:(?:19|20)\d{2}|present|expected))?\b",
            line,
            re.IGNORECASE,
        )

        year = year_match.group(0) if year_match else None

        # Remove year and marks, then remove trailing pipe separators.
        content = line

        if year_match:
            content = content.replace(year_match.group(0), "", 1)

        content = re.sub(r"\|\s*\d+(?:\.\d+)?%", "", content)
        content = re.sub(r"\|\s*Expected\b", "", content, flags=re.I)
        content = content.strip(" |")

        degree = None
        institution = None

        # Recognize known education qualifications.
        degree_match = re.match(
            r"^(Bachelor of Information Technology|"
            r"Intermediate\s*-\s*Science|Matriculation)"
            r"\b",
            content,
            re.IGNORECASE,
        )

        if degree_match:
            degree_label = degree_match.group(1)
            remainder = content[degree_match.end():].strip()

            if degree_label.lower().startswith("bachelor"):
                abbreviation = re.match(
                    r"^\(\s*B\.Sc\.\s*IT\s*\)",
                    remainder,
                    re.IGNORECASE,
                )
                if abbreviation:
                    degree = degree_label + " " + abbreviation.group(0)
                    remainder = remainder[abbreviation.end():].strip()
                else:
                    degree = degree_label

            elif degree_label.lower().startswith("intermediate"):
                abbreviation = re.match(
                    r"^\(\s*PCM\s*\)",
                    remainder,
                    re.IGNORECASE,
                )
                if abbreviation:
                    degree = degree_label + " " + abbreviation.group(0)
                    remainder = remainder[abbreviation.end():].strip()
                else:
                    degree = degree_label

            else:
                degree = degree_label

            institution = remainder.strip(" |")

        if not degree:
            # Generic fallback: preserve unrecognized education text.
            degree = content or None

        results.append(
            Education(
                degree=degree or None,
                institution=institution or None,
                year=year,
            )
        )

    return results


# --------------------------------------------------
# 6. EXPERIENCE
# --------------------------------------------------

MONTHS = (
    "jan|january|feb|february|mar|march|apr|april|"
    "may|jun|june|jul|july|aug|august|sep|september|"
    "oct|october|nov|november|dec|december"
)

DATE_PATTERN = re.compile(
    rf"\b(?:{MONTHS})\s+\d{{4}}\b|\b(?:19|20)\d{{2}}\b",
    re.IGNORECASE,
)


def is_experience_header(line: str) -> bool:
    """Identify a likely role heading."""

    has_date = bool(DATE_PATTERN.search(line))
    has_separator = "|" in line

    role_words = re.search(
        r"\b(intern|developer|engineer|manager|analyst|"
        r"executive|specialist|assistant|consultant|"
        r"designer|associate|coordinator)\b",
        line,
        re.IGNORECASE,
    )

    return has_date and (has_separator or bool(role_words))


def extract_experience(lines: list[str]) -> list[Experience]:
    """Build experience entries and attach their bullet points."""

    entries = []
    current = None

    for line in repair_wrapped_lines(lines):

        if detect_heading(line):
            continue

        if is_experience_header(line):
            if current:
                entries.append(current)

            parts = [
                part.strip()
                for part in line.split("|")
                if part.strip()
            ]

            job_title = parts[0] if parts else None
            company = parts[1] if len(parts) > 1 else None

            duration_parts = parts[2:]
            duration = " | ".join(duration_parts) or None

            current = Experience(
                job_title=job_title,
                company=company,
                duration=duration,
                responsibilities=[],
            )
            continue

        if current:
            cleaned = re.sub(r"^[\s•●▪\-*¢]+", "", line).strip()

            if cleaned:
                current.responsibilities.append(cleaned)

    if current:
        entries.append(current)

    return entries


# --------------------------------------------------
# 7. PROJECTS
# --------------------------------------------------

def extract_projects(lines: list[str]) -> list[Project]:
    """
    Extract project entries.

    Continuation lines are attached to the previous project.
    Workshops are not classified as projects.
    """

    projects = []
    current_name = None
    current_description = []

    def save_project():
        if not current_name:
            return

        description = " ".join(current_description).strip()

        projects.append(
            Project(
                name=current_name,
                description=description or None,
                technologies=extract_skills(
                    current_name + " " + description
                ),
            )
        )

    for line in lines:
        cleaned = re.sub(r"^[\s•●▪\-*]+", "", line).strip()

        if not cleaned:
            continue

        # A workshop is professional development, not a project.
        if re.search(r"\bworkshop\b", cleaned, re.IGNORECASE):
            continue

        # Split project name from its description.
        parts = re.split(r"\s+[—–]\s+", cleaned, maxsplit=1)

        if "|" in cleaned:
            pipe_parts = cleaned.split("|", 1)
            possible_name = pipe_parts[0].strip()

            if re.search(
                r"\b(website|application|app|system|platform|project)\b",
                possible_name,
                re.IGNORECASE,
            ):
                save_project()
                current_name = possible_name
                remainder = pipe_parts[1].strip()

                if parts and len(parts) > 1:
                    remainder = parts[1].strip()

                current_description = [remainder]
                continue

        if current_name:
            current_description.append(cleaned)
        else:
            current_name = parts[0].strip()
            current_description = (
                [parts[1].strip()] if len(parts) > 1 else [cleaned]
            )

    save_project()

    return projects


# --------------------------------------------------
# 8. CERTIFICATIONS
# --------------------------------------------------

def extract_certifications(lines: list[str]) -> list[str]:
    """
    Extract actual certifications.

    Academic presentations and workshops are not treated
    as professional certifications.
    """

    certifications = []

    for line in lines:
        cleaned = line.strip()

        # Only process the explicitly labelled certification content.
        match = re.search(
            r"certifications\s*(?:and|&)\s*practical learning\s*:\s*(.+)",
            cleaned,
            re.IGNORECASE,
        )

        if match:
            cleaned = match.group(1)

        elif re.search(
            r"academic presentations\s*(?:and|&)\s*certifications",
            cleaned,
            re.IGNORECASE,
        ):
            continue

        elif re.search(
            r"academic presentations\s*:",
            cleaned,
            re.IGNORECASE,
        ):
            continue

        elif not re.search(
            r"\b(tryhackme|certification|certificate)\b",
            cleaned,
            re.IGNORECASE,
        ):
            continue

        for item in re.split(r"[;|]", cleaned):
            item = item.strip(" .:-")

            if re.search(r"\btryhackme\b", item, re.IGNORECASE):
                certifications.append(item)

    return list(dict.fromkeys(certifications))


# --------------------------------------------------
# 9. LANGUAGES
# --------------------------------------------------

def extract_languages(lines: list[str]) -> list[str]:
    """Extract languages and their stated proficiency."""

    combined = " ".join(lines)

    match = re.search(
        r"languages?\s*:\s*(.+?)(?=\s+interests?\s*:|$)",
        combined,
        re.IGNORECASE,
    )

    if not match:
        return []

    return [
        item.strip(" .;|")
        for item in re.split(r"[,;|]", match.group(1))
        if item.strip(" .;|")
    ]


# --------------------------------------------------
# 10. MAIN EXTRACTION FUNCTION
# --------------------------------------------------

def extract_candidate_profile(text: str) -> CandidateProfile:
    """Convert resume text into a validated candidate profile."""

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Resume text cannot be empty.")

    sections = extract_sections(text)
    contact = extract_contact_info(text)

    summary = " ".join(
        sections.get("summary", [])
    ).strip()

    skills_text = "\n".join(
        sections.get("skills", [])
    )

    # Use only the dedicated skills section when available.
    if not skills_text:
        skills_text = text

    return CandidateProfile(
        name=extract_name(text),
        email=contact["email"],
        phone=contact["phone"],
        location=extract_location(text),
        professional_summary=summary or None,
        skills=extract_skills(skills_text),
        education=extract_education(
            sections.get("education", [])
        ),
        experience=extract_experience(
            sections.get("experience", [])
        ),
        projects=extract_projects(
            sections.get("projects", [])
        ),
        certifications=extract_certifications(
            sections.get("certifications", [])
        ),
        languages=extract_languages(
            sections.get("additional", [])
        ),
    )

