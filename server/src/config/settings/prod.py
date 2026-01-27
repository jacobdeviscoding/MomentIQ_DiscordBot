from celery.schedules import crontab
from kombu import Queue

from core.constants import CeleryQueue
from .base import *

# Production settings
DEBUG = False
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")

CELERY_TIMEZONE = "America/Los_Angeles"

# Celery broker configuration
CELERY_BROKER_URL = "redis://redis:6379/0"
CELERY_RESULT_BACKEND = "redis://redis:6379/0"


#################
# CELERY QUEUES #
#################
CELERY_TASK_DEFAULT_QUEUE = "default"
# Force all queues to be explicitly listed in `CELERY_TASK_QUEUES` to help prevent typos
CELERY_TASK_CREATE_MISSING_QUEUES = False
CELERY_TASK_QUEUES = (Queue("default"), Queue("batch"), Queue("urgent"))


def route_task(name, args, kwargs, options, task=None, **kw):
    if ":" in name:
        queue, _ = name.split(":")
        return {"queue": queue}
    return {"queue": "default"}


CELERY_TASK_ROUTES = (route_task,)

###############
# CELERY BEAT #
###############
CELERY_BEAT_SCHEDULE = {
    # STEP 1: Sync showcase products first to get latest commission rates
    "sync_all_showcase_products": {
        "task": f"{CeleryQueue.DEFAULT}:sync_all_showcase_products",
        "schedule": crontab(minute="0", hour="0"),  # Daily at GMT+0 00:00 AM
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    # STEP 2: Master workflow that chains 5 tasks SEQUENTIALLY:
    # 1. sync_all_sample_applications (takes 5+ hours)
    # 2. sync_campaigns_daily (waits for #1 to complete)
    # 3. match_sample_products (waits for #2 to complete)
    # 4. generate_affiliate_links (waits for #3 to complete)
    # 5. replace_showcase_products (waits for #4 to complete)
    # This ensures each task runs AFTER the previous one finishes, not at fixed times
    "daily_sample_workflow": {
        "task": f"{CeleryQueue.DEFAULT}:daily_sample_workflow",
        "schedule": crontab(minute="0", hour="2"),  # Daily at GMT+0 01:00 AM (starts the chain)
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    # These run independently after the workflow completes (estimated ~7+ hours after workflow starts)
    "collect_daily_metrics": {
        "task": f"{CeleryQueue.DEFAULT}:collect_daily_metrics",
        "schedule": crontab(minute="0", hour="9"),  # Daily at GMT+0 09:00 AM (after workflow expected to complete)
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    "send_weekly_report_dms": {
        "task": f"{CeleryQueue.DEFAULT}:send_weekly_report_dms",
        "schedule": crontab(minute="0", hour="10", day_of_week="0"),  # Every Sunday at GMT+0 10:00 AM
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    # DISABLED: Individual tasks now handled by daily_sample_workflow chain
    # "sync_all_sample_applications": {...},  # Now part of daily_sample_workflow
    # "sync_campaigns_daily": {...},          # Now part of daily_sample_workflow
    # "match_sample_products": {...},         # Now part of daily_sample_workflow
    # "generate_affiliate_links": {...},      # Now part of daily_sample_workflow
    # "replace_showcase_products": {...},     # Now part of daily_sample_workflow
}