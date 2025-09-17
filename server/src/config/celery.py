import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("discord_bot")  # type: ignore
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

# Ensure tasks are imported
@app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    """Ensure periodic tasks are set up correctly."""
    from django.conf import settings

    if hasattr(settings, 'CELERY_BEAT_SCHEDULE'):
        print(f"🔧 Celery: Found {len(settings.CELERY_BEAT_SCHEDULE)} scheduled tasks")
        for task_name in settings.CELERY_BEAT_SCHEDULE:
            print(f"  - {task_name}")
    else:
        print("⚠️ Celery: No CELERY_BEAT_SCHEDULE found in settings")