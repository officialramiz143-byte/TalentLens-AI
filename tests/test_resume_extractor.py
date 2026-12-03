"""
Automated tests for TalentLens AI resume extraction.

These tests use synthetic resume text only.
No real candidate information is included.
"""

from app.services.resume_extractor import extract_candidate_profile


# Synthetic resume used by the tests
SAMPLE_RESUME = """
ALEX MORGAN

+91-9000000000 | alex.morgan@example.com
LinkedIn: linkedin.com/in/alexmorgan

PROFESSIONAL SUMMARY

Information Technology graduate with experience in Python,
website development, and technical support.

CORE SKILLS

Technical Skills: Python, Java, HTML, CSS, JavaScript, SQL, Linux.
Digital Tools: Excel, PowerPoint, Google Sheets.

PROFESSIONAL EXPERIENCE

Website Development Intern | Example Technologies | Remote | December 2025 - February
2026

* Developed responsive websites using HTML, CSS and JavaScript.
* Tested website functionality and fixed layout issues.

Support Intern | Sample Solutions | Remote | August 2025 - October 2025

* Assisted users with technical issues.
* Supported customer onboarding and troubleshooting.

PROJECTS & PROFESSIONAL DEVELOPMENT

Personal Portfolio Website | WordPress — Built a portfolio website
to showcase technical skills and professional projects.

EDUCATION

Bachelor of Information Technology (B.Sc. IT) Example College | 2024-2027
Intermediate - Science (PCM) Example School | 2022-2024
Matriculation Example High School | 2020-2022

ACADEMIC PRESENTATIONS & CERTIFICATIONS

Academic Presentations: Cybersecurity Awareness.

Certifications & Practical Learning: TryHackMe - Cyber Security 101;
TryHackMe - Pre Security.

ADDITIONAL INFORMATION

Languages: Hindi (Fluent), English (Good)
"""


def get_profile():
    """Extract a structured candidate profile from synthetic resume text."""
    return extract_candidate_profile(SAMPLE_RESUME)


def test_extracts_candidate_contact_details():
    profile = get_profile()

    assert profile.name == "ALEX MORGAN"
    assert profile.email == "alex.morgan@example.com"
    assert profile.phone == "+91-9000000000"


def test_does_not_invent_missing_location():
    profile = get_profile()

    assert profile.location is None


def test_extracts_skills():
    profile = get_profile()

    assert "Python" in profile.skills
    assert "Java" in profile.skills
    assert "HTML" in profile.skills
    assert "CSS" in profile.skills


def test_extracts_education():
    profile = get_profile()

    assert len(profile.education) == 3
    assert any("Bachelor" in (item.degree or "") for item in profile.education)
    assert any("Intermediate" in (item.degree or "") for item in profile.education)
    assert any("Matriculation" in (item.degree or "") for item in profile.education)


def test_extracts_professional_experience():
    profile = get_profile()

    assert len(profile.experience) == 2
    assert any(
        "Website Development Intern" in (item.job_title or "")
        for item in profile.experience
    )
    assert any(
        "Support Intern" in (item.job_title or "")
        for item in profile.experience
    )


def test_extracts_project():
    profile = get_profile()

    assert any(
        "Personal Portfolio Website" in (item.name or "")
        for item in profile.projects
    )


def test_extracts_certifications():
    profile = get_profile()

    assert any("Cyber Security 101" in item for item in profile.certifications)
    assert any("Pre Security" in item for item in profile.certifications)


def test_extracts_languages():
    profile = get_profile()

    assert any("Hindi" in item for item in profile.languages)
    assert any("English" in item for item in profile.languages)
