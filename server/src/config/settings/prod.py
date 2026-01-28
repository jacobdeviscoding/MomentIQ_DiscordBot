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
    # Master workflow that chains ALL 8 daily tasks SEQUENTIALLY:
    # 1. sync_all_showcase_products - Gets commission rates (needed first)
    # 2. sync_all_sample_applications (takes 5+ hours)
    # 3. sync_campaigns_daily (waits for #2 to complete)
    # 4. match_sample_products (waits for #3 to complete)
    # 5. generate_affiliate_links (waits for #4 to complete)
    # 6. replace_showcase_products (waits for #5 to complete)
    # 7. collect_daily_metrics (waits for #6 to complete)
    # 8. update_creator_metrics (waits for #7 to complete)
    # This ensures each task runs AFTER the previous one finishes, not at fixed times
    "daily_sample_workflow": {
        "task": f"{CeleryQueue.DEFAULT}:daily_sample_workflow",
        "schedule": crontab(minute="0", hour="0"),  # Daily at GMT+0 00:00 AM (starts the chain)
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    "send_weekly_report_dms": {
        "task": f"{CeleryQueue.DEFAULT}:send_weekly_report_dms",
        "schedule": crontab(minute="0", hour="10", day_of_week="0"),  # Every Sunday at GMT+0 10:00 AM
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    # DISABLED: All individual tasks now handled by daily_sample_workflow chain
    # "sync_all_showcase_products": {...},    # Now part of daily_sample_workflow (step 1)
    # "sync_all_sample_applications": {...},  # Now part of daily_sample_workflow (step 2)
    # "sync_campaigns_daily": {...},          # Now part of daily_sample_workflow (step 3)
    # "match_sample_products": {...},         # Now part of daily_sample_workflow (step 4)
    # "generate_affiliate_links": {...},      # Now part of daily_sample_workflow (step 5)
    # "replace_showcase_products": {...},     # Now part of daily_sample_workflow (step 6)
    # "collect_daily_metrics": {...},         # Now part of daily_sample_workflow (step 7)
    # "update_creator_metrics": {...},        # Now part of daily_sample_workflow (step 8)
}