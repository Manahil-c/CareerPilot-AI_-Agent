import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from careerpilot.services.profile_service import load_candidate_profile

from fastapi import FastAPI

app = FastAPI(
    title="CareerPilot AI",
    version="0.1.0"
)


@app.get("/")
def root():
    return {
        "name": "CareerPilot AI",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


@app.get("/profile")
def get_profile():
    profile = load_candidate_profile()
    return profile


from careerpilot.schemas.job import JobRecord


@app.post("/jobs/analyze")
def analyze_job(job: JobRecord):
    return {
        "message": "Job received successfully",
        "job": job.model_dump()
    }

from pydantic import BaseModel, Field
from careerpilot.services.job_extractor import extract_job


class JobDescriptionRequest(BaseModel):
    description: str = Field(min_length=10)


@app.post("/jobs/extract")
def extract_job_endpoint(request: JobDescriptionRequest):
    job = extract_job(request.description)
    return job.model_dump()

from careerpilot.scoring.engine import calculate_technical_match


@app.post("/jobs/match")
def match_job(job: JobRecord):
    candidate = load_candidate_profile()

    result = calculate_technical_match(
        candidate,
        job
    )

    return {
        "candidate": candidate.name,
        "job_title": job.title,
        "matching_result": result
    }

@app.post("/jobs/evaluate")
def evaluate_job(request: JobDescriptionRequest):
    job = extract_job(request.description)

    candidate = load_candidate_profile()

    matching_result = calculate_technical_match(
        candidate,
        job
    )

    return {
        "candidate": candidate.name,
        "job": job.model_dump(),
        "matching_result": matching_result,
        "note": (
            "Technical skill coverage only. "
            "Remote eligibility, sponsorship and "
            "job availability require separate verification."
        )
    }

from fastapi import Query
from careerpilot.recommendations.engine import recommend_jobs


@app.get("/jobs/recommend")
def get_job_recommendations(
    country: str = "Pakistan",
    limit: int = Query(default=10, ge=1, le=50),
):
    return recommend_jobs(
        candidate_country=country,
        limit=limit,
    )
