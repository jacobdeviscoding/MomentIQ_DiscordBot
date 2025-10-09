# Campaign Products Sync Scheduling Guide

## Overview
The campaign products sync system can be triggered in multiple ways to keep your product database up-to-date. Here are the recommended approaches for different use cases.

## 🔄 Sync Methods

### 1. Manual API Call (Immediate)
**Best for**: Testing, immediate updates, manual triggers

```bash
# Swagger UI
POST /v1/tiktok/partner/campaigns/products/sync-all/

# cURL
curl -X POST \
  'http://localhost:8000/v1/tiktok/partner/campaigns/products/sync-all/' \
  -H 'Content-Type: application/json'
```

### 2. Django Management Command (Scheduled)
**Best for**: Automated daily/hourly syncs, cron jobs, server automation

```bash
# Basic sync
python manage.py sync_campaign_products

# Verbose output
python manage.py sync_campaign_products --verbose

# Dry run (test without saving)
python manage.py sync_campaign_products --dry-run

# Limited campaigns (for testing)
python manage.py sync_campaign_products --max-campaigns 5
```

## 📅 Recommended Schedules

### Daily Sync (Recommended)
```bash
# Cron job - Run daily at 2 AM
0 2 * * * cd /path/to/project && python manage.py sync_campaign_products >> /var/log/campaign_sync.log 2>&1
```

### Twice Daily (High-frequency updates)
```bash
# Cron job - Run at 2 AM and 2 PM
0 2,14 * * * cd /path/to/project && python manage.py sync_campaign_products >> /var/log/campaign_sync.log 2>&1
```

### Weekly (Low-frequency updates)
```bash
# Cron job - Run every Sunday at 3 AM
0 3 * * 0 cd /path/to/project && python manage.py sync_campaign_products >> /var/log/campaign_sync.log 2>&1
```

## 🐳 Docker/Container Scheduling

### Docker Compose with Cron
```yaml
version: '3.8'
services:
  campaign-sync:
    build: .
    command: >
      sh -c "
        echo '0 2 * * * cd /app && python manage.py sync_campaign_products' | crontab - &&
        crond -f
      "
    volumes:
      - ./logs:/app/logs
    depends_on:
      - db
      - redis
```

### Kubernetes CronJob
```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: campaign-products-sync
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: sync
            image: your-app:latest
            command: ["python", "manage.py", "sync_campaign_products"]
          restartPolicy: OnFailure
```

## ⚡ Advanced Scheduling Options

### 1. Celery Task (Distributed)
Create a Celery task for distributed processing:

```python
# tasks.py
from celery import shared_task
from tiktok.services.campaign_products import CampaignProductService

@shared_task
def sync_campaign_products_task():
    """Celery task to sync campaign products"""
    service = CampaignProductService()
    result = service.fetch_and_save_all_campaign_products()
    return result

# Schedule with Celery Beat
from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    'sync-campaign-products': {
        'task': 'tasks.sync_campaign_products_task',
        'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM
    },
}
```

### 2. Django-Crontab
Install and configure django-crontab:

```python
# settings.py
INSTALLED_APPS = [
    # ...
    'django_crontab',
]

CRONJOBS = [
    ('0 2 * * *', 'tiktok.management.commands.sync_campaign_products.Command'),
]
```

```bash
# Add to crontab
python manage.py crontab add

# Remove from crontab
python manage.py crontab remove
```

## 🔧 Configuration Options

### Environment Variables
```bash
# .env file
CAMPAIGN_SYNC_ENABLED=true
CAMPAIGN_SYNC_HOUR=2
CAMPAIGN_SYNC_MAX_RETRIES=3
CAMPAIGN_SYNC_TIMEOUT=3600  # 1 hour
```

### Django Settings
```python
# settings.py
CAMPAIGN_PRODUCTS_SYNC = {
    'ENABLED': True,
    'SCHEDULE_HOUR': 2,  # 2 AM
    'MAX_RETRIES': 3,
    'TIMEOUT': 3600,  # 1 hour
    'BATCH_SIZE': 10,  # Process 10 campaigns at a time
}
```

## 📊 Monitoring & Alerts

### Log Monitoring
```bash
# Monitor sync logs
tail -f /var/log/campaign_sync.log

# Check for errors
grep "ERROR" /var/log/campaign_sync.log

# Check success rate
grep "Success rate" /var/log/campaign_sync.log | tail -5
```

### Health Check Endpoint
Create a health check to monitor sync status:

```python
# views.py
def campaign_sync_health(request):
    from tiktok.models import CampaignProduct
    from django.utils import timezone
    from datetime import timedelta
    
    # Check if products were synced in last 25 hours
    cutoff = timezone.now() - timedelta(hours=25)
    recent_sync = CampaignProduct.objects.filter(
        last_synced_at__gte=cutoff
    ).exists()
    
    return JsonResponse({
        'status': 'healthy' if recent_sync else 'stale',
        'last_sync_within_25h': recent_sync,
        'total_products': CampaignProduct.objects.count()
    })
```

### Slack/Discord Notifications
```python
# Add to management command
def send_notification(result):
    if result['failed_campaigns'] > 0:
        message = f"⚠️ Campaign sync completed with {result['failed_campaigns']} failures"
        # Send to Slack/Discord webhook
```

## 🚨 Error Handling & Recovery

### Retry Logic
```bash
# Retry failed sync after 1 hour
0 3 * * * cd /path/to/project && python manage.py sync_campaign_products || (sleep 3600 && python manage.py sync_campaign_products)
```

### Partial Sync Recovery
```python
# Custom command for failed campaigns only
python manage.py sync_campaign_products --retry-failed-only
```

## 📈 Performance Optimization

### Parallel Processing
```python
# Process campaigns in parallel (future enhancement)
python manage.py sync_campaign_products --parallel --workers 4
```

### Incremental Sync
```python
# Only sync campaigns updated in last 24 hours
python manage.py sync_campaign_products --incremental
```

## 🎯 Best Practices

### 1. Timing
- **Run during off-peak hours** (2-4 AM)
- **After campaign sync** to ensure latest campaigns are included
- **Before business hours** so fresh data is available

### 2. Monitoring
- **Set up alerts** for sync failures
- **Monitor success rates** and investigate drops
- **Track sync duration** to detect performance issues

### 3. Error Handling
- **Log all errors** with campaign context
- **Implement retries** for transient failures
- **Alert on repeated failures** for the same campaigns

### 4. Data Integrity
- **Verify product counts** after sync
- **Check for missing campaigns** in sync results
- **Monitor database growth** to detect issues

## 🔄 Quick Start

1. **Test the sync manually:**
   ```bash
   python manage.py sync_campaign_products --dry-run --verbose
   ```

2. **Run actual sync:**
   ```bash
   python manage.py sync_campaign_products --verbose
   ```

3. **Set up daily cron job:**
   ```bash
   crontab -e
   # Add: 0 2 * * * cd /path/to/project && python manage.py sync_campaign_products
   ```

4. **Monitor results:**
   ```bash
   # Check Django admin
   # Review logs
   # Verify product counts
   ```

The system is now ready for automated, scheduled campaign product syncing! 🚀
