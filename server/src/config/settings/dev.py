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
