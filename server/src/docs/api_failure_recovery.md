# API Failure Recovery System

## Problem Statement

The daily cron jobs `sync_campaigns_and_products` and `match_sample_products` were failing due to TikTok API returning 504 Gateway Timeout errors. The critical issue was that the sync function **deleted all existing data first** and then tried to fetch new data from the API. When the API failed, the data was already deleted but no new data was fetched, leaving the tables empty.

### Error Example
```json
{
    "success": false,
    "status_code": 500,
    "message": null,
    "data": null,
    "errors": {
        "error": "HTTP status error: 504 Server Error: Gateway Time-out for url: https://open-api.tiktokglobalshop.com/affiliate_partner/202405/campaigns?access_token=..."
    }
}
```

## Solution: Backup and Restore Safety Mechanism

### Overview
Implemented a backup-and-restore approach that protects against API failures:

1. **Create backup** of existing data before any changes
2. **Test API connectivity** before deleting any data  
3. **Only delete old data** if API calls succeed
4. **Restore backup** if API calls fail after deletion

### Key Changes

#### 1. Enhanced `sync_campaigns_and_products` Function
**File:** `server/src/worker/sync_sample_applications.py`

**Before:**
```python
# Step 1: Delete all data first (DANGEROUS!)
clear_and_reset_tables(CampaignProduct, Campaign)

# Step 2: Try to fetch new data (might fail)
campaigns_data = partner_api.get_campaigns(...)
```

**After:**
```python
# Step 1: Create backup first (SAFE!)
backup_data = _create_campaigns_backup()

# Step 2: Test API connectivity before deleting anything
campaigns_data = partner_api.get_campaigns(...)  # Test call

# Step 3: Only delete if API works
clear_and_reset_tables(CampaignProduct, Campaign)

# Step 4: If API fails after deletion, restore backup
if api_fails_after_deletion:
    _restore_campaigns_backup(backup_data)
```

#### 2. New Backup Functions
**File:** `server/src/worker/sync_sample_applications.py`

- `_create_campaigns_backup()`: Creates in-memory backup of campaigns and products
- `_restore_campaigns_backup(backup_data)`: Restores data from backup

#### 3. Database Helper Utilities
**File:** `server/src/utils/database_helpers.py`

- `backup_and_clear_campaigns_safely()`: Safe backup-and-clear operation
- `restore_campaigns_from_backup(backup_data)`: Restore using Django model objects

### Safety Features

#### 1. Pre-deletion API Testing
```python
# Test API connectivity BEFORE deleting any data
try:
    campaigns_data = partner_api.get_campaigns(...)
    if not campaigns_data:
        # Don't delete existing data if API returns no data
        return {"status": "completed", "errors": ["Kept existing data"]}
except Exception:
    # API failed - don't delete anything
    return {"status": "error", "campaigns_deleted": 0}
```

#### 2. Automatic Backup Restore
```python
# Check if data was deleted but API failed
if current_count == 0 and backup_count > 0:
    logger.warning("🚨 Data was deleted but API failed - restoring backup...")
    restore_result = _restore_campaigns_backup(backup_data)
```

#### 3. Comprehensive Status Reporting
New status codes:
- `completed`: Normal successful sync
- `error`: API failed before deletion (no data loss)
- `error_with_backup_restored`: API failed after deletion, backup restored
- `error_backup_restore_failed`: Critical failure (data loss possible)

### Usage

#### 1. Test the New System
```bash
# Test backup and restore functionality
cd server/src
python test_backup_restore.py

# Test the improved sync function
python manage.py test_safe_sync --verbose

# Test with dry run
python manage.py test_safe_sync --dry-run --verbose
```

#### 2. Monitor Daily Cron Jobs
The existing cron jobs will now use the improved safety mechanism:

```python
# In config/settings/prod.py
CELERY_BEAT_SCHEDULE = {
    "sync_campaigns_and_products": {
        "task": f"{CeleryQueue.DEFAULT}:sync_campaigns_and_products",
        "schedule": crontab(minute="45", hour="23"),  # Daily at 23:45
    },
}
```

#### 3. Check Logs for Safety Operations
Look for these log messages:
- `💾 Creating backup of existing campaigns and campaign products...`
- `🔍 Testing TikTok API connectivity before proceeding...`
- `🚨 Data was deleted but API failed - attempting to restore from backup...`
- `✅ Successfully restored X campaigns and Y products from backup`

### Benefits

1. **Zero Data Loss**: Existing data is preserved when API fails
2. **Graceful Degradation**: System continues working with old data during API outages
3. **Automatic Recovery**: No manual intervention needed for API failures
4. **Comprehensive Logging**: Full visibility into backup/restore operations
5. **Backward Compatibility**: Existing cron jobs work without changes

### Error Handling Scenarios

#### Scenario 1: API Fails Before Deletion
- **Result**: No data loss, existing data preserved
- **Status**: `error`
- **Action**: Retry later when API is working

#### Scenario 2: API Fails After Deletion
- **Result**: Backup automatically restored
- **Status**: `error_with_backup_restored`
- **Action**: Check API connectivity, retry later

#### Scenario 3: API Works Normally
- **Result**: Fresh data synced successfully
- **Status**: `completed`
- **Action**: None needed

#### Scenario 4: Backup Restore Fails (Critical)
- **Result**: Potential data loss
- **Status**: `error_backup_restore_failed`
- **Action**: Manual intervention required

### Monitoring and Alerts

Monitor these metrics:
- `backup_used: true` - Indicates API failures
- `status: error_backup_restore_failed` - Critical alerts needed
- Backup creation/restore times
- Data count consistency before/after sync

### Future Enhancements

1. **Persistent Backups**: Store backups in files/database for disaster recovery
2. **Incremental Sync**: Only sync changed data to reduce API load
3. **Circuit Breaker**: Temporarily disable sync after repeated API failures
4. **Health Checks**: API connectivity monitoring and alerting
5. **Rollback Commands**: Manual commands to restore from specific backups
