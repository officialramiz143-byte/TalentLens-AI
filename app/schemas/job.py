"""
Pydantic schemas for job description analysis.
"""

from pydantic import BaseModel, Field


class JobDescriptionRequest(BaseModel):
    """Input received from the job description analysis API."""

    job_description: str = Field(
        min_length=30,
        max_length=20000,
        description="Full text of the job description."
    )


class JobDescriptionAnalysis(BaseModel):
    """Structured information extracted from a job description."""

    job_title: str | None = None
    company: str | None = None

    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)

    minimum_experience: str | None = None
    education_requirements: list[str] = Field(default_factory=list)

    responsibilities: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
