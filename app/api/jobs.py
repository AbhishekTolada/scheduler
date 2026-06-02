from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Job, JobStatus
from app.schemas import JobResponse


router = APIRouter(
    prefix="/jobs",
    tags=["Jobs"]
)


@router.get(
    "/",
    response_model=list[JobResponse]
)
def get_jobs(
    status: JobStatus | None = Query(
        default=None,
        description="Filter by job status"
    ),
    skip: int = Query(
        default=0,
        ge=0
    ),
    limit: int = Query(
        default=100,
        ge=1,
        le=1000
    ),
    db: Session = Depends(get_db)
):
    query = db.query(Job)

    if status:
        query = query.filter(
            Job.status == status
        )

    jobs = (
        query
        .order_by(Job.createdAt.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return jobs


@router.get(
    "/{job_id}",
    response_model=JobResponse
)
def get_job(
    job_id: int,
    db: Session = Depends(get_db)
):
    job = (
        db.query(Job)
        .filter(Job.id == job_id)
        .first()
    )

    if not job:
        raise HTTPException(
            status_code=404,
            detail=f"Job with id={job_id} not found"
        )

    return job


@router.get(
    "/candidate/{candidate_id}",
    response_model=list[JobResponse]
)
def get_jobs_by_candidate(
    candidate_id: str,
    db: Session = Depends(get_db)
):
    jobs = (
        db.query(Job)
        .filter(
            Job.candidateId == candidate_id
        )
        .order_by(Job.createdAt.desc())
        .all()
    )

    return jobs


@router.get(
    "/job-reference/{job_reference}",
    response_model=list[JobResponse]
)
def get_jobs_by_jobid(
    job_reference: str,
    db: Session = Depends(get_db)
):
    jobs = (
        db.query(Job)
        .filter(
            Job.jobId == job_reference
        )
        .order_by(Job.createdAt.desc())
        .all()
    )

    return jobs


@router.get(
    "/status/{status}",
    response_model=list[JobResponse]
)
def get_jobs_by_status(
    status: JobStatus,
    db: Session = Depends(get_db)
):
    jobs = (
        db.query(Job)
        .filter(
            Job.status == status
        )
        .order_by(Job.createdAt.desc())
        .all()
    )

    return jobs


@router.get("/stats/summary")
def job_summary(
    db: Session = Depends(get_db)
):
    total = db.query(Job).count()

    pending = (
        db.query(Job)
        .filter(
            Job.status == JobStatus.PENDING
        )
        .count()
    )

    queued = (
        db.query(Job)
        .filter(
            Job.status == JobStatus.QUEUED
        )
        .count()
    )

    processing = (
        db.query(Job)
        .filter(
            Job.status == JobStatus.PROCESSING
        )
        .count()
    )

    completed = (
        db.query(Job)
        .filter(
            Job.status == JobStatus.COMPLETED
        )
        .count()
    )

    failed = (
        db.query(Job)
        .filter(
            Job.status == JobStatus.FAILED
        )
        .count()
    )

    return {
        "total": total,
        "pending": pending,
        "queued": queued,
        "processing": processing,
        "completed": completed,
        "failed": failed
    }