from celery import Celery
from celery.schedules import schedule

from app.config import settings


celery_app = Celery(
    "interview_scheduler",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)


celery_app.conf.update(
    # Timezone
    timezone="UTC",
    enable_utc=True,

    # Serialization
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],

    # Reliability
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,

    # Time limits
    task_soft_time_limit=240,
    task_time_limit=300,

    # Broker settings
    broker_connection_retry_on_startup=True,

    # Result backend settings
    result_expires=3600,

    # Worker settings
    worker_disable_rate_limits=False,

    # Task routing
    task_default_queue="default",

    # Event monitoring (required for Flower)
    worker_send_task_events=True,
    task_send_sent_event=True,
)


# Beat Scheduler
celery_app.conf.beat_schedule = {
    "fetch-brassring-jobs": {
        "task": "app.tasks.fetch_brassring_jobs",
        "schedule": schedule(30.0),
    },
    "scan-pending-interviews": {
        "task": "app.tasks.scan_pending_interviews",
        "schedule": schedule(5.0),
    },
}


# Automatically discover tasks
celery_app.autodiscover_tasks(
    [
        "app",
    ]
)