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
    "get_sample_requests": {
        "task": f"{CeleryQueue.URGENT}:get_sample_requests",
        "schedule": crontab(minute="0", hour="12"),
        "options": {"queue": CeleryQueue.URGENT},
    },
    "sync_all_sample_applications": {
        "task": f"{CeleryQueue.DEFAULT}:sync_all_sample_applications",
        "schedule": crontab(minute="0", hour="0"),  # Daily at GMT+0 00:00 AM
        "options": {"queue": CeleryQueue.DEFAULT},
    }
}