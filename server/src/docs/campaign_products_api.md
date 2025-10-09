# TikTok Campaign Products API

## Overview
The Campaign Products API allows you to retrieve products for a specific TikTok affiliate partner campaign. This API follows the same patterns as other TikTok Partner APIs and includes automatic pagination, error handling, and retry logic.

## Endpoint
```
GET /v1/tiktok/partner/campaigns/products/
```

## Authentication
- Requires TikTok Partner authentication
- Uses `x-tts-access-token` header automatically
- Requires "Creator matchmaking" category asset cipher

## Parameters

### Required Parameters
- **campaign_id** (string): The campaign ID to get products for

### Optional Parameters
- **product_name** (string): Filter by product name
- **product_id** (string): Filter by product ID  
- **shop_name** (string): Filter by shop name
- **review_status** (string): Filter by review status
  - Valid values: `PENDING`, `APPROVED`, `REJECTED`
- **category_id** (string): Filter by category ID

## Request Examples

### Basic Request
```bash
GET /v1/tiktok/partner/campaigns/products/?campaign_id=7373988288167036678
```

### With Filters
```bash
GET /v1/tiktok/partner/campaigns/products/?campaign_id=7373988288167036678&review_status=PENDING&shop_name=Test%20Shop
```

### cURL Example
```bash
curl -X GET \
  'http://localhost:8000/v1/tiktok/partner/campaigns/products/?campaign_id=7373988288167036678&review_status=PENDING' \
  -H 'Content-Type: application/json'
```

## Response Format

### Success Response (200)
```json
{
  "success": true,
  "data": {
    "products": [
      {
        "id": "1729442777527587334",
        "review_status": "PENDING",
        "name": "test case number 4 test case number 4",
        "main_image_url": "https://p16-oec-va.ibyteimg.com/...",
        "lowest_price": {
          "currency": "USD",
          "amount": "1.1"
        },
        "highest_price": {
          "currency": "USD",
          "amount": "12.21"
        },
        "inventory": 89,
        "shop_name": "my_shop",
        "total_commission_rate": 6600,
        "creator_commission_rate": 1000,
        "partner_commission_rate": 5600,
        "open_collaboration_commission_rate": 1000,
        "is_available": true,
        "product_sales": 10,
        "category": {
          "id": "12222",
          "name": "COMPUTER"
        },
        "sample_quota": 12,
        "sku_information_list": [...],
        "product_description": "<p>This is an example product description.</p>"
      }
    ],
    "product_ids": ["1729442777527587334"],
    "total_found": 1,
    "campaign_id": "7373988288167036678",
    "filters_applied": {
      "product_name": null,
      "product_id": null,
      "shop_name": null,
      "review_status": "PENDING",
      "category_id": null
    }
  },
  "message": "Campaign products retrieved successfully. Found 1 products for campaign 7373988288167036678."
}
```

### Error Response (400)
```json
{
  "success": false,
  "errors": {
    "campaign_id": "Campaign ID is required"
  }
}
```

### Error Response (500)
```json
{
  "success": false,
  "errors": {
    "error": "TikTok API error (code 16032012): only affiliate partner cipher can access this api"
  }
}
```

## Features

### ✅ Automatic Pagination
- Handles TikTok's pagination automatically
- Collects all products across multiple pages
- Uses `next_page_token` for pagination

### ✅ Error Handling
- Comprehensive error logging
- Retry logic for timeout issues (3 attempts)
- Detailed error messages for debugging

### ✅ Authentication Management
- Automatic partner token handling
- Creator matchmaking cipher selection
- Fallback cipher logic

### ✅ Response Processing
- Extracts product IDs for convenience
- Includes filter information in response
- Validates response format

## Implementation Details

### Files Modified/Created
1. **`server/src/integration/tiktok.py`** - Added `get_campaign_products()` method
2. **`server/src/tiktok/handlers/campaigns.py`** - Added `get_campaign_products()` handler
3. **`server/src/api/v1/tiktok/partner/campaigns.py`** - Added `GetCampaignProductsView` class
4. **`server/src/api/v1/tiktok/partner/urls.py`** - Added URL route

### URL Mapping
```python
path(
    "campaigns/products/",
    GetCampaignProductsView.as_view(),
    name="partner_get_campaign_products",
),
```

### Method Signature
```python
def get_campaign_products(
    self,
    campaign_id: str,
    product_name: Optional[str] = None,
    product_id: Optional[str] = None,
    shop_name: Optional[str] = None,
    review_status: Optional[str] = None,
    category_id: Optional[str] = None
) -> List[Dict[str, Any]]:
```

## Testing
Run the test script to verify the API:
```bash
python test_campaign_products_api.py
```

## Notes
- API follows TikTok's official documentation
- Uses the same authentication and cipher logic as campaigns API
- Includes comprehensive logging for debugging
- Supports all filter parameters from TikTok's API specification
