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


def convert_to_utc(dt):
    """
    Convert timezone-aware or naive datetime to UTC.
    """

    if not dt:
        return None

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(timezone.utc)


@celery_app.task(name="app.tasks.fetch_brassring_jobs")
def fetch_brassring_jobs():

    db = SessionLocal()

    try:
        logger.info("Fetching jobs from BrassRing API")

        response = http_client.get(settings.BRASSRING_API_URL)
        response.raise_for_status()

        jobs_data = response.json()

        inserted_count = 0

        for item in jobs_data:

            job_id = item.get("jobId")
            candidate_id = item.get("candidateId")

            if not job_id or not candidate_id:
                continue

            # ----------------------------
            # ORIGINAL TIMESTAMPS
            # ----------------------------
            original_added_on = parse_datetime(item["addedOn"]) if item.get("addedOn") else None
            original_requested_time = parse_datetime(item["requestedTime"]) if item.get("requestedTime") else None
            original_scheduled_time = parse_datetime(item["scheduledTime"]) if item.get("scheduledTime") else None

            # ----------------------------
            # UTC CONVERSION
            # ----------------------------
            added_on = convert_to_utc(original_added_on)
            requested_time = convert_to_utc(original_requested_time)
            scheduled_time = convert_to_utc(original_scheduled_time)

            job = Job(
                clientId=item.get("clientId"),
                jobId=job_id,
                candidateId=candidate_id,

                # original timestamps (as received)
                originalAddedOn=original_added_on,
                originalRequestedTime=original_requested_time,
                originalScheduledTime=original_scheduled_time,

                # UTC timestamps (system use)
                addedOn=added_on,
                requestedTime=requested_time,

                requestedTimezone=item.get("requestedTimezone"),

                scheduledTime=scheduled_time,
                scheduledTimezone=item.get("scheduledTimezone"),

                jobDescription=item.get("jobDescription"),
                resume=item.get("resume"),

                status=JobStatus.PENDING
            )

            try:
                db.add(job)
                db.commit()
                inserted_count += 1

            except IntegrityError:
                db.rollback()

        logger.info("Inserted %s new jobs", inserted_count)

    except Exception:
        db.rollback()
        logger.exception("Error fetching BrassRing jobs")

    finally:
        db.close()


@celery_app.task(name="app.tasks.scan_pending_interviews")
def scan_pending_interviews():

    db = SessionLocal()

    try:
        now = datetime.now(timezone.utc)

        jobs = (
            db.query(Job)
            .filter(
                Job.status == JobStatus.PENDING,
                Job.scheduledTime.isnot(None),
                Job.scheduledTime <= now
            )
            .with_for_update(skip_locked=True)
            .all()
        )

        if not jobs:
            return

        for job in jobs:
            job.status = JobStatus.QUEUED

        db.commit()

        for job in jobs:
            process_interview.delay(job.id)

        logger.info("Queued %s jobs for processing", len(jobs))

    except Exception:
        db.rollback()
        logger.exception("Error scanning pending interviews")

    finally:
        db.close()


@celery_app.task(
    bind=True,
    max_retries=3,
    retry_backoff=True,
    retry_jitter=True,
    name="app.tasks.process_interview"
)
def process_interview(self, job_id: int):

    db = SessionLocal()

    try:
        job = (
            db.query(Job)
            .filter(Job.id == job_id)
            .with_for_update()
            .first()
        )

        if not job:
            return

        if job.status in (JobStatus.COMPLETED, JobStatus.FAILED):
            return

        job.status = JobStatus.PROCESSING
        db.commit()

        payload = {
            "request": {
                "clientId": job.clientId,
                "jobId": job.jobId,
                "candidateId": job.candidateId,

                "addedOn": job.addedOn.isoformat() if job.addedOn else None,
                "requestedTime": job.requestedTime.isoformat() if job.requestedTime else None,
                "requestedTimezone": job.requestedTimezone,

                "scheduledTime": job.scheduledTime.isoformat() if job.scheduledTime else None,
                "scheduledTimezone": job.scheduledTimezone,

                "jobDescription": job.jobDescription,
                "resume": job.resume
            }
        }

        logger.info("Processing job %s", job.id)

        response = http_client.post(
            settings.DOGRAH_API_URL,
            json=payload
        )

        response.raise_for_status()

        job.status = JobStatus.COMPLETED
        db.commit()

        logger.info("Completed job %s", job.id)

    except httpx.HTTPError as exc:

        db.rollback()

        current_retry = self.request.retries

        job = db.query(Job).filter(Job.id == job_id).first()

        if job:
            job.retry_count = current_retry + 1

            if current_retry >= self.max_retries:
                job.status = JobStatus.FAILED

            db.commit()

        raise self.retry(exc=exc)

    except Exception:

        db.rollback()

        job = db.query(Job).filter(Job.id == job_id).first()

        if job:
            job.status = JobStatus.FAILED
            db.commit()

        logger.exception("Fatal error processing job %s", job_id)

    finally:
        db.close()