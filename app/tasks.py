import logging
from datetime import datetime, timezone

import httpx
from dateutil.parser import parse as parse_datetime
from sqlalchemy.exc import IntegrityError

from app.celery_worker import celery_app
from app.database import SessionLocal
from app.models import Job, JobStatus
from app.config import settings


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s"
)

logger = logging.getLogger(__name__)


http_client = httpx.Client(
    timeout=httpx.Timeout(
        connect=5.0,
        read=20.0,
        write=20.0,
        pool=20.0
    )
)


@celery_app.task(name="app.tasks.fetch_brassring_jobs")
def fetch_brassring_jobs():
    db = SessionLocal()

    try:
        logger.info("Fetching jobs from BrassRing API")

        response = http_client.get(
            settings.BRASSRING_API_URL
        )

        response.raise_for_status()

        jobs_data = response.json()

        inserted_count = 0

        for item in jobs_data:

            job_id = item.get("jobId")
            candidate_id = item.get("candidateId")

            if not job_id or not candidate_id:
                continue

            scheduled_time = None

            if item.get("scheduledTime"):
                parsed = parse_datetime(
                    item["scheduledTime"]
                )

                scheduled_time = (
                    parsed
                    if parsed.tzinfo
                    else parsed.replace(
                        tzinfo=timezone.utc
                    )
                )

            added_on = None

            if item.get("addedOn"):
                added_on = parse_datetime(
                    item["addedOn"]
                )

            requested_time = None

            if item.get("requestedTime"):
                requested_time = parse_datetime(
                    item["requestedTime"]
                )

            job = Job(
                clientId=item.get("clientId"),

                jobId=job_id,

                candidateId=candidate_id,

                addedOn=added_on,

                requestedTime=requested_time,

                requestedTimezone=item.get(
                    "requestedTimezone"
                ),

                scheduledTime=scheduled_time,

                scheduledTimezone=item.get(
                    "scheduledTimezone"
                ),

                jobDescription=item.get(
                    "jobDescription"
                ),

                resume=item.get(
                    "resume"
                ),

                status=JobStatus.PENDING
            )

            try:
                db.add(job)
                db.commit()

                inserted_count += 1

            except IntegrityError:
                db.rollback()

        logger.info(
            "Successfully inserted %s new jobs",
            inserted_count
        )

    except Exception:
        db.rollback()

        logger.exception(
            "Error while fetching BrassRing jobs"
        )

    finally:
        db.close()


@celery_app.task(
    name="app.tasks.scan_pending_interviews"
)
def scan_pending_interviews():

    db = SessionLocal()

    try:
        now = datetime.now(
            timezone.utc
        )

        jobs = (
            db.query(Job)
            .filter(
                Job.status == JobStatus.PENDING,
                Job.scheduledTime.isnot(None),
                Job.scheduledTime <= now
            )
            .with_for_update(
                skip_locked=True
            )
            .all()
        )

        if not jobs:
            return

        for job in jobs:
            job.status = JobStatus.QUEUED

        db.commit()

        for job in jobs:
            process_interview.delay(
                job.id
            )

        logger.info(
            "Queued %s jobs for processing",
            len(jobs)
        )

    except Exception:
        db.rollback()

        logger.exception(
            "Error scanning pending jobs"
        )

    finally:
        db.close()


@celery_app.task(
    bind=True,
    max_retries=3,
    retry_backoff=True,
    retry_jitter=True,
    name="app.tasks.process_interview"
)
def process_interview(
    self,
    job_id: int
):
    db = SessionLocal()

    try:

        job = (
            db.query(Job)
            .filter(
                Job.id == job_id
            )
            .with_for_update()
            .first()
        )

        if not job:
            logger.warning(
                "Job %s not found",
                job_id
            )
            return

        if job.status in (
            JobStatus.COMPLETED,
            JobStatus.FAILED
        ):
            return

        job.status = JobStatus.PROCESSING

        db.commit()

        payload = {
            "candidateId":
                job.candidateId,

            "jobId":
                job.jobId,

            "clientId":
                job.clientId,

            "scheduledTime":
                (
                    job.scheduledTime.isoformat()
                    if job.scheduledTime
                    else None
                ),

            "jobDescription":
                job.jobDescription,

            "resume":
                job.resume
        }

        logger.info(
            "Processing Job ID=%s",
            job.id
        )

        response = http_client.post(
            settings.DOGRAH_API_URL,
            json=payload
        )

        response.raise_for_status()

        job.status = JobStatus.COMPLETED

        db.commit()

        logger.info(
            "Successfully completed Job ID=%s",
            job.id
        )

    except httpx.HTTPError as exc:

        db.rollback()

        current_retry = (
            self.request.retries
        )

        job = (
            db.query(Job)
            .filter(
                Job.id == job_id
            )
            .first()
        )

        if job:

            job.retry_count = (
                current_retry + 1
            )

            if (
                current_retry >=
                self.max_retries
            ):
                job.status = (
                    JobStatus.FAILED
                )

                logger.error(
                    "Job %s failed after retries",
                    job.id
                )

            db.commit()

        raise self.retry(exc=exc)

    except Exception:

        db.rollback()

        job = (
            db.query(Job)
            .filter(
                Job.id == job_id
            )
            .first()
        )

        if job:
            job.status = (
                JobStatus.FAILED
            )

            db.commit()

        logger.exception(
            "Fatal error processing job %s",
            job_id
        )

    finally:
        db.close()