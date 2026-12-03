
from pydantic import BaseModel, Field


# Education details for a candidate
class Education(BaseModel):
    degree: str | None = None
    institution: str | None = None
    year: str | None = None


# Professional experience details
class Experience(BaseModel):
    job_title: str | None = None
    company: str | None = None
    duration: str | None = None
    responsibilities: list[str] = Field(default_factory=list)


# Project details
class Project(BaseModel):
    name: str | None = None
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)


# Main candidate profile
class CandidateProfile(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None

    professional_summary: str | None = None

    skills: list[str] = Field(default_factory=list)

    education: list[Education] = Field(default_factory=list)

    experience: list[Experience] = Field(default_factory=list)

    projects: list[Project] = Field(default_factory=list)

    certifications: list[str] = Field(default_factory=list)

    languages: list[str] = Field(default_factory=list)

