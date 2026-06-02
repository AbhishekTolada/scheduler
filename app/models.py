from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Text,
    Enum as SqlEnum,
    UniqueConstraint,
    Index
)
from sqlalchemy.orm import declarative_base


Base = declarative_base()


class JobStatus(str, Enum):
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class Job(Base):
    __tablename__ = "jobs"

    __table_args__ = (
        UniqueConstraint(
            "jobId",
            "candidateId",
            name="uq_job_candidate"
        ),

        Index(
            "idx_job_status_schedule",
            "status",
            "scheduledTime"
        ),

        Index(
            "idx_job_candidate",
            "candidateId"
        ),

        Index(
            "idx_job_jobid",
            "jobId"
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    clientId = Column(
        String(255),
        nullable=False,
        index=True
    )

    jobId = Column(
        String(255),
        nullable=False
    )

    candidateId = Column(
        String(255),
        nullable=False
    )

    addedOn = Column(
        DateTime(timezone=True),
        nullable=True
    )

    requestedTime = Column(
        DateTime(timezone=True),
        nullable=True
    )

    requestedTimezone = Column(
        String(100),
        nullable=True
    )

    scheduledTime = Column(
        DateTime(timezone=True),
        nullable=True
    )

    scheduledTimezone = Column(
        String(100),
        nullable=True
    )

    jobDescription = Column(
        Text,
        nullable=True
    )

    resume = Column(
        Text,
        nullable=True
    )

    status = Column(
        SqlEnum(JobStatus),
        nullable=False,
        default=JobStatus.PENDING,
        index=True
    )

    retry_count = Column(
        Integer,
        nullable=False,
        default=0
    )

    createdAt = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    updatedAt = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self):
        return (
            f"<Job("
            f"id={self.id}, "
            f"jobId='{self.jobId}', "
            f"candidateId='{self.candidateId}', "
            f"status='{self.status}'"
            f")>"
        )