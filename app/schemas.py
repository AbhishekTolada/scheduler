from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models import JobStatus


class JobBase(BaseModel):
    clientId: str
    jobId: str
    candidateId: str

    addedOn: Optional[datetime] = None

    requestedTime: Optional[datetime] = None
    requestedTimezone: Optional[str] = None

    scheduledTime: Optional[datetime] = None
    scheduledTimezone: Optional[str] = None

    jobDescription: Optional[str] = None
    resume: Optional[str] = None


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    clientId: Optional[str] = None
    jobId: Optional[str] = None
    candidateId: Optional[str] = None

    addedOn: Optional[datetime] = None

    requestedTime: Optional[datetime] = None
    requestedTimezone: Optional[str] = None

    scheduledTime: Optional[datetime] = None
    scheduledTimezone: Optional[str] = None

    jobDescription: Optional[str] = None
    resume: Optional[str] = None

    status: Optional[JobStatus] = None
    retry_count: Optional[int] = None


class JobResponse(JobBase):
    id: int

    status: JobStatus
    retry_count: int

    createdAt: datetime
    updatedAt: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class HealthResponse(BaseModel):
    status: str


class RootResponse(BaseModel):
    message: str