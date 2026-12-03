"""
Main FastAPI application for TalentLens AI.
"""

from pathlib import Path
import uuid

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.services.resume_parser import extract_resume
from app.services.resume_extractor import extract_candidate_profile
from app.services.job_analyzer import analyze_job_description
from app.services.matching_engine import calculate_match

from app.schemas.job import JobDescriptionRequest
from app.schemas.matching import (
    ResumeJobMatchRequest,
    BulkResumeJobMatchRequest,
)


app = FastAPI(
    title="TalentLens AI",
    description="AI-powered Resume Screening Agent",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://talentlens-hiring-ui.onrender.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_BULK_FILES = 20


@app.get("/")
def home():
    return {
        "message": "Welcome to TalentLens AI",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


def process_resume_file(filename: str | None, content: bytes):
    """Validate, store, and extract a single resume."""

    extension = Path(filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported.",
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Empty file.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 5 MB limit.",
        )

    if extension == ".pdf" and not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file.",
        )

    if extension == ".docx" and not content.startswith(b"PK"):
        raise HTTPException(
            status_code=400,
            detail="Invalid DOCX file.",
        )

    unique_name = f"{uuid.uuid4().hex}{extension}"

    file_path = UPLOAD_DIR / unique_name

    try:
        file_path.write_bytes(content)
        extracted_text = extract_resume(str(file_path))

        if not extracted_text or not extracted_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No readable text found in the resume.",
            )

        candidate_profile = extract_candidate_profile(extracted_text)

        return {
            "filename": filename,
            "saved_as": unique_name,
            "candidate_profile": candidate_profile.model_dump(),
        }

    except HTTPException:
        file_path.unlink(missing_ok=True)
        raise

    except Exception:
        import logging
        logging.exception("Resume processing failed")
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Unable to process this resume.",
        )


@app.post("/upload-resume")
async def upload_resume(file: UploadFile = File(...)):
    """Existing single-resume upload workflow."""

    content = await file.read(MAX_FILE_SIZE + 1)

    try:
        result = process_resume_file(file.filename, content)

        return {
            "message": "Resume uploaded and processed successfully",
            **result,
        }

    finally:
        await file.close()


@app.post("/upload-resumes")
async def upload_resumes(files: list[UploadFile] = File(...)):
    """Process multiple resumes independently in one request."""

    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please select at least one resume"        )

    if len(files) > MAX_BULK_FILES:
        for uploaded_file in files:
            await uploaded_file.close()

        raise HTTPException(
            status_code=400,
            detail=f"You can upload a maximum of {MAX_BULK_FILES} resumes at once.",
        )

    results = []

    for uploaded_file in files:
        filename = uploaded_file.filename or "unnamed-file"

        try:
            content = await uploaded_file.read(MAX_FILE_SIZE + 1)
            result = process_resume_file(filename, content)

            results.append({
                "status": "success",
                **result,
            })

        except HTTPException as error:
            results.append({
                "status": "failed",
                "filename": filename,
                "status_code": error.status_code,
                "error": error.detail,
            })

        except Exception:
            results.append({
                "status": "failed",
                "filename": filename,
                "status_code": 500,
                "error": "Unable to process this resume.",
            })

        finally:
            await uploaded_file.close()

    successful = sum(
        result["status"] == "success"
        for result in results
    )

    failed = len(results) - successful

    return {
        "message": "Bulk resume processing completed.",
        "total": len(results),
        "successful": successful,
        "failed": failed,
        "results": results,
    }


@app.post("/analyze-job-description")
def analyze_job(request: JobDescriptionRequest):
    """Accept job description text and return structured requirements."""

    try:
        analysis = analyze_job_description(request.job_description)

        return {
            "message": "Job description analyzed successfully",
            "job_analysis": analysis.model_dump(),
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


@app.post("/match-resume-to-job")
def match_resume_to_job(request: ResumeJobMatchRequest):
    """Return an explainable resume-to-job matching result."""

    result = calculate_match(
        request.candidate_profile,
        request.job_analysis,
    )

    return {
        "message": "Resume-to-job matching completed successfully",
        "match_result": result.model_dump(),
    }


@app.post("/match-resumes-to-job")
def match_resumes_to_job(request: BulkResumeJobMatchRequest):
    """Match multiple candidates against one job and return ranked results."""

    results = []

    for candidate in request.candidates:
        try:
            match = calculate_match(
                candidate.candidate_profile,
                request.job_analysis,
            )

            results.append({
                "filename": candidate.filename,
                "status": "success",
                "candidate_name": match.candidate_name,
                "match_result": match.model_dump(),
            })

        except Exception:
            results.append({
                "filename": candidate.filename,
                "status": "failed",
                "error": "Matching could not be completed for this candidate.",
            })

    # Assessed results first, sorted by score descending.
    # Unassessed candidates remain visible but are not treated as ranked.
    results.sort(
        key=lambda item: (
            item.get("status") == "success"
            and item["match_result"].get("match_level") != "Not assessed",
            item.get("match_result", {}).get("overall_score", -1),
        ),
        reverse=True,
    )

    successful = sum(item["status"] == "success" for item in results)
    failed = len(results) - successful

    return {
        "message": "Bulk resume matching completed.",
        "total_candidates": len(results),
        "successful": successful,
        "failed": failed,
        "results": results,
    }


_original_openapi = app.openapi


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    schema = _original_openapi()
    schema["openapi"] = "3.0.3"

    components = schema.get("components", {}).get("schemas", {})

    for model in components.values():
        for prop in model.get("properties", {}).values():

            if prop.get("contentMediaType") == "application/octet-stream":
                prop.pop("contentMediaType", None)
                prop["format"] = "binary"

            items = prop.get("items", {})

            if items.get("contentMediaType") == "application/octet-stream":
                items.pop("contentMediaType", None)
                items["format"] = "binary"

    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi

