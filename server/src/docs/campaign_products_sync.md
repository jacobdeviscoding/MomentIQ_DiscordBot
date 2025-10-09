# TikTok Campaign Products Sync System

## Overview
This system automatically fetches and stores products for all TikTok affiliate partner campaigns in the database. It processes all campaigns stored in the database and retrieves their associated products via the TikTok Partner API.

## Database Model: CampaignProduct

### Fields
- **Primary Identifiers**
  - `product_id` - TikTok product ID
  - `campaign_id` - TikTok campaign ID
  
- **Product Information**
  - `name` - Product name (max 1000 chars)
  - `shop_name` - Shop name (indexed)
  - `main_image_url` - Product image URL
  - `product_description` - Full product description
  
- **Category & Status**
  - `category_id` - Product category ID (indexed)
  - `category_name` - Product category name
  - `review_status` - PENDING, APPROVED, REJECTED (indexed)
  - `is_available` - Product availability (indexed)
  
- **Pricing**
  - `lowest_price_amount` - Lowest price amount
  - `lowest_price_currency` - Price currency
  - `highest_price_amount` - Highest price amount
  - `highest_price_currency` - Price currency
  
- **Inventory & Sales**
  - `inventory` - Available inventory count
  - `product_sales` - Total sales count
  - `sample_quota` - Sample quota available
  
- **Commission Rates** (stored as integers, e.g., 2200 = 22.00%)
  - `total_commission_rate` - Total commission rate
  - `creator_commission_rate` - Creator commission rate
  - `partner_commission_rate` - Partner commission rate
  - `open_collaboration_commission_rate` - Open collaboration rate
  
- **Additional Data**
  - `sku_information_list` - JSON field with SKU details
  - `raw_data` - Complete API response (JSON)
  - `last_synced_at` - Last sync timestamp

### Indexes & Constraints
- **Unique Constraint**: `(product_id, campaign_id)` - Prevents duplicates
- **Indexes**: Optimized for common queries by campaign, status, shop, category

## API Endpoints

### 1. Get Campaign Products
```
GET /v1/tiktok/partner/campaigns/products/?campaign_id=123456
```
**Purpose**: Get products for a specific campaign
**Parameters**: 
- `campaign_id` (required)
- `product_name`, `product_id`, `shop_name`, `review_status`, `category_id` (optional filters)

### 2. Sync All Campaign Products
```
POST /v1/tiktok/partner/campaigns/products/sync-all/
```
**Purpose**: Fetch and save products for ALL campaigns in database
**Process**:
1. Gets all campaign IDs from Campaign table
2. Calls TikTok API for each campaign
3. Saves/updates all products in CampaignProduct table
4. Returns comprehensive statistics

## Service: CampaignProductService

### Key Methods

#### `fetch_and_save_all_campaign_products()`
- Processes all campaigns in database
- Fetches products for each campaign via TikTok API
- Saves/updates products in database
- Returns detailed statistics

#### `save_products_from_api(campaign_id, products_data)`
- Saves products from API response to database
- Handles create/update logic
- Extracts and normalizes all product fields
- Returns save statistics

#### Query Methods
- `get_products_by_campaign(campaign_id)` - Products for specific campaign
- `get_products_by_status(review_status)` - Products by review status
- `get_available_products()` - Only available products
- `get_products_by_shop(shop_name)` - Products from specific shop
- `get_product_stats()` - Overall statistics

## Usage Examples

### 1. Sync All Campaign Products
```bash
curl -X POST \
  'http://localhost:8000/v1/tiktok/partner/campaigns/products/sync-all/' \
  -H 'Content-Type: application/json'
```

**Response**:
```json
{
  "success": true,
  "data": {
    "sync_result": {
      "total_campaigns": 53,
      "successful_campaigns": 52,
      "failed_campaigns": 1,
      "total_products_saved": 245,
      "total_products_updated": 89,
      "errors": ["Failed to process campaign 123: API timeout"]
    },
    "summary": {
      "total_campaigns_processed": 53,
      "successful_campaigns": 52,
      "failed_campaigns": 1,
      "total_products_saved": 245,
      "total_products_updated": 89,
      "success_rate": "98.1%"
    }
  },
  "message": "Campaign products sync completed. Processed 53 campaigns, saved 245 new products, updated 89 existing products."
}
```

### 2. Query Products Programmatically
```python
from tiktok.services.campaign_products import CampaignProductService

service = CampaignProductService()

# Get all approved products
approved_products = service.get_products_by_status('APPROVED')

# Get products for specific campaign
campaign_products = service.get_products_by_campaign('7558675623801554701')

# Get statistics
stats = service.get_product_stats()
print(f"Total products: {stats['total_products']}")
print(f"Approved products: {stats['approved_products']}")
```

## Django Admin Interface

### Features
- **List View**: Product ID, campaign, name, shop, status, price, commission
- **Filters**: Review status, availability, shop, category, sync date
- **Search**: Product ID, campaign ID, name, shop name, category
- **Fieldsets**: Organized sections for different data types
- **Custom Actions**: Mark as synced, bulk operations
- **Display Methods**: Formatted prices, commission percentages, truncated names

### Access
Navigate to `/admin/` → TikTok → Campaign products

## Database Migration

### Apply Migration
```bash
python manage.py migrate tiktok 0014_add_campaign_product_model
```

### Migration Details
- Creates `tiktok_campaign_products` table
- Adds unique constraint on `(product_id, campaign_id)`
- Creates optimized indexes for common queries
- Supports JSON fields for SKU data and raw API responses

## Error Handling

### Common Issues
1. **Campaign Not Found**: Campaign exists in DB but not in TikTok
2. **API Timeouts**: TikTok API slow response (handled with retries)
3. **Invalid Product Data**: Missing required fields (logged and skipped)
4. **Authentication Errors**: Partner token issues (fails entire sync)

### Monitoring
- All operations logged with detailed context
- Error messages include campaign/product IDs
- Statistics track success/failure rates
- Database constraints prevent duplicate entries

## Performance Considerations

### Optimization
- Batch database operations with transactions
- Indexes on commonly queried fields
- JSON fields for flexible data storage
- Update-or-create logic prevents duplicates

### Scalability
- Processes campaigns sequentially (can be parallelized)
- Handles large product catalogs efficiently
- Pagination handled automatically by TikTok API integration
- Database designed for millions of products

## Testing

### Test Script
```bash
python test_campaign_products_model.py
```

### Manual Testing
1. Apply migration
2. Ensure campaigns exist in database
3. Call sync API endpoint
4. Verify products in Django admin
5. Check logs for any errors

## Integration Points

### Dependencies
- **Campaign Model**: Source of campaign IDs to process
- **PartnerAPI**: TikTok API integration for fetching products
- **Partner Authentication**: Required for API access
- **Category Assets**: Creator matchmaking cipher for API calls

### Related Systems
- **Campaign Sync**: Should run before product sync
- **Sample Applications**: May reference these products
- **Creator Showcase**: May feature these products
- **Commission Tracking**: Uses commission rate data
