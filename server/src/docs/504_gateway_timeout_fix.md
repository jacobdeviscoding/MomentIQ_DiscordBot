# 504 Gateway Timeout Fix for TikTok API

## Problem Analysis

The TikTok API was returning **504 Gateway Timeout** errors during daily cron job execution:

```json
{
    "success": false,
    "status_code": 500,
    "message": null,
    "data": null,
    "errors": {
        "error": "HTTP status error: 504 Server Error: Gateway Time-out for url: https://open-api.tiktokglobalshop.com/affiliate_partner/202405/campaigns?..."
    }
}
```

### Root Causes Identified

1. **Insufficient Retry Logic**: The existing retry mechanism only handled `Timeout` and `ConnectionError` exceptions, but 504 errors are `HTTPError` exceptions that weren't being retried.

2. **No Server Error Differentiation**: The code treated all HTTP errors the same way, but 5xx server errors (like 504) should be retried while 4xx client errors should not.

3. **Short Retry Intervals**: The original 2-4-6 second retry pattern was too aggressive for server-side issues that may need more time to resolve.

4. **No Circuit Breaker**: Repeated failures could overwhelm the API without any protection mechanism.

## Solution Implemented

### 1. Enhanced HTTP Error Handling

**File**: `server/src/integration/tiktok.py`

- **Before**: Only `Timeout` and `ConnectionError` were retried
- **After**: 5xx server errors (500, 502, 503, 504) are now retried with longer backoff

```python
# New retry logic for server errors
if response.status_code >= 500 and response.status_code < 600:
    # Server error - retry with longer backoff
    wait_time = retry_count * 3  # 3s, 6s, 9s for server errors
    logger.warning(f"🔄 Server error {response.status_code}, retrying in {wait_time}s")
    time.sleep(wait_time)
    continue
```

### 2. Advanced Retry Mechanism with Circuit Breaker

**File**: `server/src/utils/api_retry.py`

Created a comprehensive retry system with:

- **Exponential Backoff**: `1s → 2s → 4s → 8s` with jitter
- **Circuit Breaker**: Opens after 10 failures, stays open for 10 minutes
- **Smart Error Classification**: Retries 5xx errors, fails fast on 4xx errors
- **Monitoring**: Circuit breaker status tracking

```python
# Usage in sync functions
campaigns_data = retry_tiktok_api_call(
    partner_api.get_campaigns,
    campaign_type="MY_CAMPAIGNS",
    query_type_filter="DEFAULT",
    status=CampaignStatus.ONGOING
)
```

### 3. Enhanced Error Logging

**File**: `server/src/tiktok/mixins/tiktok.py`

Added detailed logging for HTTP errors with specific guidance:

```python
if status_code == 504:
    logger.error("⚠️ 504 Gateway Timeout - TikTok servers are overloaded or slow")
    logger.error("💡 This error will be retried automatically by the calling code")
```

### 4. Circuit Breaker Protection

**File**: `server/src/worker/sync_sample_applications.py`

Added circuit breaker error handling to preserve data when API is consistently failing:

```python
except CircuitBreakerError as cb_error:
    # Circuit breaker is open - don't delete data, keep existing data
    return {
        "status": "error",
        "circuit_breaker_open": True,
        "error": error_msg,
        "errors": ["Existing data preserved due to circuit breaker protection"]
    }
```

## Technical Details

### Retry Strategy Comparison

| Error Type | Before | After |
|------------|--------|-------|
| 504 Gateway Timeout | ❌ No retry | ✅ Retry with 3s, 6s, 9s backoff |
| 502 Bad Gateway | ❌ No retry | ✅ Retry with exponential backoff |
| 503 Service Unavailable | ❌ No retry | ✅ Retry with exponential backoff |
| 500 Internal Server Error | ❌ No retry | ✅ Retry with exponential backoff |
| 400 Bad Request | ❌ Failed immediately | ✅ Still fails immediately (correct) |
| Network Timeout | ✅ Retry 2s, 4s, 6s | ✅ Enhanced with exponential backoff |

### Circuit Breaker States

1. **CLOSED** (Normal): All requests pass through
2. **OPEN** (Failing): Requests fail fast, API is protected
3. **HALF_OPEN** (Testing): Single request allowed to test recovery

### Configuration

```python
TIKTOK_API_RETRY_CONFIG = APIRetryConfig(
    max_retries=4,                    # 5 total attempts
    base_delay=2.0,                   # Start with 2s delay
    max_delay=30.0,                   # Cap at 30s
    exponential_base=2.0,             # Double each time
    jitter=True,                      # Add randomness
    retryable_status_codes=[500, 502, 503, 504],
    circuit_breaker_threshold=10,     # Open after 10 failures
    circuit_breaker_timeout=600       # Stay open for 10 minutes
)
```

## Testing

### Test the Enhanced Retry Mechanism

```bash
cd server/src
python test_api_retry.py
```

### Test the Complete Sync Function

```bash
cd server/src
python manage.py test_safe_sync --dry-run --verbose
```

## Expected Results

### Before the Fix
- ❌ 504 errors caused immediate failure
- ❌ Data was deleted but not replaced
- ❌ No recovery mechanism
- ❌ Subsequent sync jobs failed due to missing data

### After the Fix
- ✅ 504 errors are automatically retried up to 5 times
- ✅ Exponential backoff prevents overwhelming the server
- ✅ Circuit breaker protects against cascading failures
- ✅ Data is preserved when API is consistently failing
- ✅ Detailed logging helps with troubleshooting
- ✅ System automatically recovers when API comes back online

## Monitoring

### Check Circuit Breaker Status

```python
from utils.api_retry import get_circuit_breaker_status
status = get_circuit_breaker_status()
print(f"Circuit breaker: {status['state']} (failures: {status['failure_count']})")
```

### Log Messages to Watch For

- `🔄 Server error 504, retrying in Xs` - Normal retry behavior
- `🚨 Circuit breaker OPENED after X failures` - API protection activated
- `✅ Circuit breaker reset to CLOSED state` - API recovered
- `🚨 Circuit breaker is open - TikTok API is temporarily unavailable` - Data preserved

## Operational Impact

1. **Improved Reliability**: 504 errors no longer cause data loss
2. **Better Performance**: Exponential backoff reduces server load
3. **Faster Recovery**: System automatically recovers when API is healthy
4. **Data Protection**: Circuit breaker prevents data deletion during outages
5. **Better Monitoring**: Detailed logs help identify and resolve issues quickly

## Future Enhancements

1. **Metrics Collection**: Add Prometheus/StatsD metrics for retry patterns
2. **Alert Integration**: Send alerts when circuit breaker opens
3. **Dynamic Configuration**: Adjust retry parameters based on API performance
4. **Health Checks**: Proactive API health monitoring before sync operations
