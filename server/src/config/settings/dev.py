from celery.schedules import crontab
from kombu import Queue
from core.constants import CeleryQueue
from .base import *

print("Dev Config file loaded")

DEBUG = True
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")

# Celery Configuration for Development
CELERY_BROKER_URL = "redis://redis:6379/0"
CELERY_RESULT_BACKEND = "redis://redis:6379/0"
CELERY_TASK_ALWAYS_EAGER = False  # Set to True for synchronous testing
CELERY_TASK_EAGER_PROPAGATES = True

# Celery Queues for Development
CELERY_TASK_DEFAULT_QUEUE = "default"
CELERY_TASK_CREATE_MISSING_QUEUES = False
CELERY_TASK_QUEUES = (Queue("default"), Queue("batch"), Queue("urgent"))

def route_task(name, args, kwargs, options, task=None, **kw):
    if ":" in name:
        queue, _ = name.split(":")
        return {"queue": queue}
    return {"queue": "default"}

CELERY_TASK_ROUTES = (route_task,)

# Celery Beat Schedule for Development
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
        "schedule": crontab(minute="0", hour="2"),  # Daily at GMT+0 01:00 AM (1 hour after showcase sync)
        # For testing: uncomment next line to run every 2 minutes
        # "schedule": crontab(minute="*/2"),  # Every 2 minutes for testing
        "options": {"queue": str(CeleryQueue.DEFAULT)},  # Convert enum to string
    },
    # Daily incremental campaign sync - compares and updates campaigns
    "sync_campaigns_daily": {
        "task": f"{CeleryQueue.DEFAULT}:sync_campaigns_daily",
        "schedule": crontab(minute="0", hour="4"),  # Daily at GMT+0 05:30 AM (after all other sync tasks)
        # For testing: uncomment next line to run every 10 minutes
        # "schedule": crontab(minute="*/10"),  # Every 10 minutes for testing
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    "match_sample_products": {
        "task": f"{CeleryQueue.DEFAULT}:match_sample_products",
        "schedule": crontab(minute="0", hour="5"),  # Daily at GMT+0 05:00 AM (creates SampleProductMatch records)
        # For testing: uncomment next line to run every 4 minutes
        # "schedule": crontab(minute="*/4"),  # Every 4 minutes for testing
        "options": {"queue": str(CeleryQueue.DEFAULT)},  # Convert enum to string
    },
    # NEW: Separate task for generating affiliate links (30 min delay for TikTok API)
    "generate_affiliate_links": {
        "task": f"{CeleryQueue.DEFAULT}:generate_affiliate_links",
        "schedule": crontab(minute="30", hour="5"),  # Daily at GMT+0 05:30 AM (30 min after match_sample_products)
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    # NEW: Separate task for replacing showcase products (30 min delay for TikTok API)
    "replace_showcase_products": {
        "task": f"{CeleryQueue.DEFAULT}:replace_showcase_products",
        "schedule": crontab(minute="0", hour="6"),  # Daily at GMT+0 06:00 AM (30 min after generate_affiliate_links)
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    "collect_daily_metrics": {
        "task": f"{CeleryQueue.DEFAULT}:collect_daily_metrics",
        "schedule": crontab(minute="30", hour="6"),  # Daily at GMT+0 06:30 AM (after showcase replacement)
        # For testing: uncomment next line to run every 6 minutes
        # "schedule": crontab(minute="*/6"),  # Every 6 minutes for testing
        "options": {"queue": str(CeleryQueue.DEFAULT)},  # Convert enum to string
    },
    "update_creator_metrics": {
        "task": f"{CeleryQueue.DEFAULT}:update_creator_metrics",
        "schedule": crontab(minute="35", hour="6"),  # Daily at GMT+0 06:45 AM (after metrics collection)
        # For testing: uncomment next line to run every 8 minutes
        # "schedule": crontab(minute="*/8"),  # Every 8 minutes for testing
        "options": {"queue": str(CeleryQueue.DEFAULT)},  # Convert enum to string
    },
    "send_weekly_report_dms": {
        "task": f"{CeleryQueue.DEFAULT}:send_weekly_report_dms",
        "schedule": crontab(minute="0", hour="9", day_of_week="0"),  # Every Sunday at GMT+0 09:00 AM
        # For testing: uncomment next line to run every 10 minutes
        # "schedule": crontab(minute="*/10"),  # Every 10 minutes for testing
        "options": {"queue": str(CeleryQueue.DEFAULT)},
    },
    # "sync_campaigns_and_products": {
    #     "task": f"{CeleryQueue.DEFAULT}:sync_campaigns_and_products",
    #     "schedule": crontab(minute="10", hour="0"),  # Daily at GMT+0 00:10 AM (10 minutes after showcase sync)
    #     "options": {"queue": str(CeleryQueue.DEFAULT)},  # Convert enum to string
    # },
    # ALTERNATIVE: Comprehensive sync (replaces individual sync tasks above)
    # Uncomment this and comment out the three tasks above to use comprehensive sync
    # "sync_all_tiktok_data": {
    #     "task": f"{CeleryQueue.DEFAULT}:sync_all_tiktok_data",
    #     "schedule": crontab(minute="0", hour="0"),  # Daily at GMT+0 00:00 AM
    #     "options": {"queue": str(CeleryQueue.DEFAULT)},
    # }
}

# Debug: Print the schedule to confirm it's loaded
print(f"🔧 DEBUG: CELERY_BEAT_SCHEDULE loaded with {len(CELERY_BEAT_SCHEDULE)} tasks:")
for task_name, config in CELERY_BEAT_SCHEDULE.items():
    print(f"  - {task_name}: {config['schedule']}")


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/
STATIC_URL = "/static/static/"
MEDIA_URL = "/static/media/"

MEDIA_ROOT = "/vol/web/media"
STATIC_ROOT = "/vol/web/static"
