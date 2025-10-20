# Swagger API Documentation Updates - Enhanced Error Handling

## Overview

The Swagger API documentation has been updated to reflect the comprehensive **504 Gateway Timeout fix** and enhanced error handling mechanisms implemented for TikTok API integrations.

## 🔄 Updated API Endpoints

### 1. **Get Campaigns** - `/v1/tiktok/partner/campaigns/`

**New Error Responses:**

- **500 Internal Server Error**: Now includes enhanced retry mechanism details
  ```json
  {
    "success": false,
    "errors": {
      "error": "TikTok API server error after 5 attempts: 504 Server Error: Gateway Time-out"
    },
    "message": "Enhanced retry mechanism automatically retried 504/502/503 errors with exponential backoff"
  }
  ```

- **503 Service Unavailable**: New circuit breaker protection response
  ```json
  {
    "success": false,
    "circuit_breaker_open": true,
    "errors": ["Circuit breaker is OPEN. Try again in 300 seconds"],
    "message": "API protection activated due to repeated failures. Existing data preserved."
  }
  ```

### 2. **Get Campaign Products** - `/v1/tiktok/partner/campaigns/products/`

**Enhanced Error Documentation:**

- **500 Internal Server Error**: Updated with retry mechanism information
  ```json
  {
    "success": false,
    "errors": {
      "error": "TikTok API server error after 5 attempts: 504 Server Error: Gateway Time-out"
    },
    "message": "504/502/503 errors are automatically retried with exponential backoff (2s→4s→8s→16s)"
  }
  ```

- **503 Service Unavailable**: Circuit breaker protection details
  ```json
  {
    "success": false,
    "circuit_breaker_open": true,
    "errors": ["Circuit breaker is OPEN. API protection active."],
    "message": "TikTok API is experiencing issues. Circuit breaker activated to prevent cascading failures."
  }
  ```

### 3. **Sync All Campaign Products** - `/v1/tiktok/partner/campaigns/products/sync-all/`

**Major Documentation Updates:**

**Enhanced Description:**
- Added section on "🛡️ Enhanced Error Handling (NEW)"
- Documented 504 Gateway Timeout automatic retry (up to 5 times)
- Explained exponential backoff strategy (2s→4s→8s→16s)
- Described circuit breaker protection
- Highlighted data protection mechanisms

**New Error Responses:**

- **500 Internal Server Error**: Comprehensive error handling details
  ```json
  {
    "success": false,
    "errors": {
      "error": "TikTok API server error after 5 attempts: 504 Server Error: Gateway Time-out"
    },
    "message": "Enhanced retry mechanism: 504/502/503 errors automatically retried with exponential backoff. Data preserved during failures.",
    "backup_used": true,
    "campaigns_restored": 25,
    "products_restored": 1250
  }
  ```

- **503 Service Unavailable**: Circuit breaker protection with data preservation
  ```json
  {
    "success": false,
    "status": "error",
    "circuit_breaker_open": true,
    "errors": ["Circuit breaker is OPEN. Try again in 600 seconds"],
    "message": "TikTok API protection activated. Existing campaign and product data preserved to prevent data loss.",
    "campaigns_deleted": 0,
    "campaign_products_deleted": 0,
    "backup_used": false
  }
  ```

### 4. **Match Sample Products** - `/v1/tiktok/partner/campaigns/products/match-sample-products/`

**Updated Error Handling:**

- **500 Internal Server Error**: Enhanced with troubleshooting guidance
  ```json
  {
    "success": false,
    "errors": {
      "error": "Sample product matching failed: No campaign products available (API sync may have failed)"
    },
    "message": "If this error occurs, check if sync_all_campaign_products completed successfully. Enhanced retry mechanism protects against data loss during API failures.",
    "suggestion": "Run sync_all_campaign_products API first to ensure campaign product data is available"
  }
  ```

## 🛡️ New Error Handling Features Documented

### 1. **Enhanced Retry Mechanism**
- **Automatic Retries**: 504, 502, 503, 500 server errors are automatically retried
- **Exponential Backoff**: 2s → 4s → 8s → 16s → 32s delays between retries
- **Smart Classification**: Only retries server errors (5xx), fails fast on client errors (4xx)
- **Maximum Attempts**: Up to 5 total attempts before giving up

### 2. **Circuit Breaker Protection**
- **Threshold**: Opens after 10 consecutive failures
- **Timeout**: Stays open for 10 minutes (600 seconds)
- **Data Protection**: Preserves existing data when circuit breaker is open
- **Status Monitoring**: Real-time circuit breaker state tracking

### 3. **Data Backup and Restore**
- **Backup Before Delete**: Creates in-memory backup before clearing tables
- **Automatic Restore**: Restores data if API fails after deletion
- **Zero Data Loss**: Prevents empty tables during API outages
- **Status Reporting**: Clear indication when backup/restore is used

## 📊 Response Field Additions

### New Response Fields for Error Scenarios:

- **`circuit_breaker_open`**: Boolean indicating if circuit breaker protection is active
- **`backup_used`**: Boolean indicating if data was restored from backup
- **`campaigns_restored`**: Number of campaigns restored from backup
- **`products_restored`**: Number of products restored from backup
- **`campaigns_deleted`**: Number of campaigns deleted (0 when protected)
- **`campaign_products_deleted`**: Number of products deleted (0 when protected)

## 🔍 Monitoring and Troubleshooting

### Key Log Messages Users Should Watch For:

1. **Normal Retry Behavior:**
   - `🔄 Server error 504, retrying in Xs`
   - `✅ API call succeeded on attempt X`

2. **Circuit Breaker Events:**
   - `🚨 Circuit breaker OPENED after X failures`
   - `✅ Circuit breaker reset to CLOSED state`

3. **Data Protection:**
   - `🚨 Data was deleted but API failed - attempting to restore from backup`
   - `✅ Successfully restored X campaigns and Y products from backup`

## 🎯 Benefits for API Users

1. **Improved Reliability**: APIs no longer fail permanently due to temporary TikTok server issues
2. **Data Safety**: Database tables are never left empty due to API timeouts
3. **Self-Healing**: System automatically recovers when TikTok API becomes available
4. **Better Monitoring**: Clear error messages and status indicators
5. **Operational Visibility**: Detailed response fields for troubleshooting

## 📝 Swagger UI Access

- **Local Development**: `http://localhost:8000/swagger/`
- **Production**: Check your `SWAGGER_ENABLE` environment variable
- **API Schema**: `http://localhost:8000/api/schema.json`

## 🔮 Next Steps for Users

1. **Review Updated Documentation**: Check the enhanced error response examples in Swagger UI
2. **Update Error Handling**: Modify client code to handle new response fields (`circuit_breaker_open`, `backup_used`)
3. **Monitor Circuit Breaker**: Watch for 503 responses indicating circuit breaker activation
4. **Test Resilience**: The APIs are now much more resilient to TikTok API issues

## 📋 Summary of Changes

| API Endpoint | Changes Made |
|--------------|--------------|
| **Get Campaigns** | ✅ Added 503 circuit breaker response, enhanced 500 error details |
| **Get Campaign Products** | ✅ Added 503 circuit breaker response, enhanced 500 error details |
| **Sync All Campaign Products** | ✅ Major description update, new error handling section, enhanced responses |
| **Match Sample Products** | ✅ Enhanced 500 error with troubleshooting guidance |

**All TikTok Partner API endpoints now have comprehensive error handling documentation that reflects the enhanced retry mechanism and circuit breaker protection.**
