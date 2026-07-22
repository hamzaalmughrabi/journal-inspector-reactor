"""
workers/celery_app.py — Celery application configuration.
Broker: Redis | Backend: Redis
"""
from __future__ import annotations

from celery import Celery
from celery.signals import worker_ready
from kombu import Queue

from researcher_eval.config import settings

# ── App ───────────────────────────────────────────────────────────────────────
celery_app = Celery(
    "researcher_eval",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["researcher_eval.workers.tasks"],
)

# ── Configuration ─────────────────────────────────────────────────────────────
celery_app.conf.update(
    # Serialization
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # Timeouts
    task_soft_time_limit=settings.celery_task_soft_time_limit,
    task_time_limit=settings.celery_task_time_limit,
    # Reliability
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
    # Result expiry (24h)
    result_expires=86_400,
    # Concurrency
    worker_concurrency=settings.celery_worker_concurrency,
    # Routing
    task_default_queue="default",
    task_queues=(
        Queue("default"),
        Queue("batch_processing"),
        Queue("reports"),
    ),
    task_routes={
        "researcher_eval.workers.tasks.process_batch_job": {"queue": "batch_processing"},
        "researcher_eval.workers.tasks.resolve_and_collect": {"queue": "batch_processing"},
        "researcher_eval.workers.tasks.generate_report_task": {"queue": "reports"},
    },
    # Beat schedule (optional periodic cleanup)
    beat_schedule={},
)


@worker_ready.connect
def on_worker_ready(sender, **kwargs):
    """Log when worker starts and pre-load the SJR database."""
    import logging
    logger = logging.getLogger(__name__)
    logger.info("Celery worker ready. Pre-loading SJR database...")
    try:
        from researcher_eval.agents.agent2_collector import get_sjr_db
        db = get_sjr_db()
        logger.info("SJR database pre-loaded in worker.")
    except Exception as e:
        logger.warning(f"SJR pre-load failed: {e}")
