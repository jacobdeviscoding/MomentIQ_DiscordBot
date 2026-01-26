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
    "sync_all_showcase_products": {
        "task": f"{CeleryQueue.DEFAULT}:sync_all_showcase_products",
        "schedule": crontab(minute="0", hour="0"),  # Daily at GMT+0 00:00 AM (FIRST - to get latest commission rates)
        # For testing: uncomment next line to run every 3 minutes
        # "schedule": crontab(minute="*/3"),  # Every 3 minutes for testing
        "options": {"queue": str(CeleryQueue.DEFAULT)},  # Convert enum to string
    },
    "sync_all_sample_applications": {
        "task": f"{CeleryQueue.DEFAULT}:sync_all_sample_applications",
        "schedule": crontab(minute="0", hour="1"),  # Daily at GMT+0 01:00 AM (1 hour after showcase sync)
        # For testing: uncomment next line to run every 2 minutes
        # "schedule": crontab(minute="*/2"),  # Every 2 minutes for testing
        "options": {"queue": str(CeleryQueue.DEFAULT)},  # Convert enum to string
    },
    "match_sample_products": {
        "task": f"{CeleryQueue.DEFAULT}:match_sample_products",
        "schedule": crontab(minute="0", hour="2"),  # Daily at GMT+0 02:00 AM (creates SampleProductMatch records)
        # For testing: uncomment next line to run every 4 minutes
        # "schedule": crontab(minute="*/4"),  # Every 4 minutes for testing
        "options": {"queue": str(CeleryQueue.DEFAULT)},  # Convert enum to string
    },
    # NEW: Separate task for generating affiliate links (30 min delay for TikTok API)
    "generate_affiliate_links": {
        "task": f"{CeleryQueue.DEFAULT}:generate_affiliate_links",
        "schedule": crontab(minute="30", hour="2"),  # Daily at GMT+0 02:30 AM (30 min after match_sample_products)
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    # NEW: Separate task for replacing showcase products (30 min delay for TikTok API)
    "replace_showcase_products": {
        "task": f"{CeleryQueue.DEFAULT}:replace_showcase_products",
        "schedule": crontab(minute="0", hour="3"),  # Daily at GMT+0 03:00 AM (30 min after generate_affiliate_links)
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    "collect_daily_metrics": {
        "task": f"{CeleryQueue.DEFAULT}:collect_daily_metrics",
        "schedule": crontab(minute="30", hour="3"),  # Daily at GMT+0 03:30 AM (after showcase replacement)
        # For testing: uncomment next line to run every 6 minutes
        # "schedule": crontab(minute="*/6"),  # Every 6 minutes for testing
        "options": {"queue": str(CeleryQueue.DEFAULT)},  # Convert enum to string
    },
    "send_weekly_report_dms": {
        "task": f"{CeleryQueue.DEFAULT}:send_weekly_report_dms",
        "schedule": crontab(minute="0", hour="9", day_of_week="0"),  # Every Sunday at GMT+0 09:00 AM
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    # Daily incremental campaign sync - compares and updates campaigns
    "sync_campaigns_daily": {
        "task": f"{CeleryQueue.DEFAULT}:sync_campaigns_daily",
        "schedule": crontab(minute="0", hour="4"),  # Daily at GMT+0 04:00 AM (after all showcase tasks complete)
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    # "sync_campaigns_and_products": {
    #     "task": f"{CeleryQueue.DEFAULT}:sync_campaigns_and_products",
    #     "schedule": crontab(minute="10", hour="0"),  # Daily at GMT+0 00:10 AM (10 minutes after showcase sync)
    #     # For testing: uncomment next line to run every 5 minutes
    #     # "schedule": crontab(minute="*/5"),  # Every 5 minutes for testing
    #     "options": {"queue": str(CeleryQueue.DEFAULT)},  # Convert enum to string
    # },
    # ALTERNATIVE: Comprehensive sync (replaces individual sync tasks above)
    # Uncomment this and comment out the three tasks above to use comprehensive sync
    # "sync_all_tiktok_data": {
    #     "task": f"{CeleryQueue.DEFAULT}:sync_all_tiktok_data",
    #     "schedule": crontab(minute="30", hour="23"),  # Daily at GMT+0 23:30 (30 minutes before sample apps)
    #     "options": {"queue": str(CeleryQueue.DEFAULT)},
    # }
}