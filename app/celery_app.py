from __future__ import annotations

from celery import Celery
from kombu import Queue

from app.config import settings

celery_app = Celery(
    "transformation_platform",
    broker=settings.broker_url,
    backend=settings.result_backend_url,
    include=["app.tasks.base"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_default_queue="default",
    task_queues=(
        Queue("default"),
        Queue("csv_processing"),
        Queue("xml_processing"),
        Queue("json_processing"),
        Queue("edi_processing"),
        Queue("db_processing"),
        Queue("manual_review"),
        Queue("dead_letter"),
    ),
)

celery_app.autodiscover_tasks(["app.tasks"])
