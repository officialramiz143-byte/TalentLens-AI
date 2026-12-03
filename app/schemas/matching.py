"""
Pydantic schemas for explainable resume-to-job matching.
"""

from pydantic import BaseModel, Field

from app.schemas.candidate import CandidateProfile
from app.schemas.job import JobDescriptionAnalysis


class ResumeJobMatchRequest(BaseModel):
    """Candidate and job information supplied to the matching engine."""

    candidate_profile: CandidateProfile
    job_analysis: JobDescriptionAnalysis


class BulkCandidateMatchRequest(BaseModel):
    filename: str
    candidate_profile: CandidateProfile


class BulkResumeJobMatchRequest(BaseModel):
    candidates: list[BulkCandidateMatchRequest] = Field(min_length=1, max_length=20)
    job_analysis: JobDescriptionAnalysis


class MatchComponent(BaseModel):
    """Score and explanation for one matching category."""

    score: float | None = None
    weight: float = 0
    status: str
    explanation: str


class SkillMatchDetails(BaseModel):
    """Matched and missing required and preferred skills."""

    matched_required: list[str] = Field(default_factory=list)
    missing_required: list[str] = Field(default_factory=list)
    matched_preferred: list[str] = Field(default_factory=list)
    missing_preferred: list[str] = Field(default_factory=list)


class ResumeJobMatchResult(BaseModel):
    """Complete explainable matching result."""

    candidate_name: str | None = None
    job_title: str | None = None

    overall_score: float
    match_level: str

    skill_details: SkillMatchDetails

    components: dict[str, MatchComponent]

    explanation: str
    disclaimer: str = (
        "This score is an informational matching aid, not a hiring decision."
    )
