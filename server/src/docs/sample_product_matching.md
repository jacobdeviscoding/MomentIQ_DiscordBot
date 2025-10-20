# Sample Product Matching System

## Overview
This system automatically matches new sample applications with campaign products based on product IDs. When creators request samples, the system finds the corresponding products in your campaign catalog and creates detailed match records for tracking and analysis.

## How It Works

### 1. Daily Sample Applications
- New sample applications arrive daily in `NewSampleApplication` model
- Each contains: creator info, Discord ID, sample product ID, commission rate, etc.

### 2. Matching Process
- System searches `CampaignProduct` table for products with matching IDs
- **Match Criteria**: `sample_product_id` (from sample app) = `product_id` (from campaign product)
- Creates `SampleProductMatch` records with combined data

### 3. Match Records
- Stores creator information (username, Discord ID)
- Sample application data (commission rates, sample product ID)
- Campaign product data (pricing, inventory, category, shop details)
- Match metadata (status, date, references)

## Database Model: SampleProductMatch

### Key Fields
- **Creator Info**: `creator`, `discord_id`
- **Sample Data**: `sample_application_id`, `sample_product_id`, `sample_commission_rate`
- **Product Data**: `campaign_id`, `product_id`, `product_name`, `shop_name`
- **Commission Rates**: Sample vs campaign commission comparisons
- **Product Details**: Category, pricing, inventory, availability
- **Match Info**: `match_status`, `match_date`, `last_synced_at`

### Unique Constraints
- `(sample_application_id, product_id)` - Prevents duplicate matches

## API Endpoints

### Match Sample Products
```
POST /v1/tiktok/partner/campaigns/products/match-samples/
```

**Parameters:**
- `limit` (optional) - Limit number of sample applications to process

**Response Example:**
```json
{
  "success": true,
  "data": {
    "matching_result": {
      "total_sample_apps": 10,
      "matches_found": 8,
      "matches_created": 6,
      "matches_updated": 2,
      "no_matches": 2,
      "errors": []
    },
    "summary": {
      "total_sample_applications_processed": 10,
      "matches_found": 8,
      "new_matches_created": 6,
      "existing_matches_updated": 2,
      "no_matches_found": 2,
      "success_rate": "80.0%"
    },
    "statistics": {
      "total_matches": 156,
      "active_matches": 145,
      "approved_matches": 134,
      "unique_creators": 23,
      "unique_campaigns": 45
    }
  }
}
```

## Management Command

### Basic Usage
```bash
# Match all new sample applications
python manage.py match_sample_products

# Verbose output
python manage.py match_sample_products --verbose

# Test without creating matches
python manage.py match_sample_products --dry-run

# Limit processing (for testing)
python manage.py match_sample_products --limit 10

# Clean up old matches
python manage.py match_sample_products --cleanup-old 30
```

## Service: SampleProductMatchingService

### Key Methods

#### `match_new_sample_applications(limit=None)`
- Processes new sample applications (from last 24 hours only)
- Searches for matching campaign products
- Creates/updates match records
- Returns detailed statistics
- Note: Only processes recently detected applications, not all historical records

#### Query Methods
- `get_matches_by_creator(creator)` - Matches for specific creator
- `get_matches_by_discord_id(discord_id)` - Matches by Discord ID
- `get_active_matches()` - All active matches
- `get_approved_available_matches()` - Ready-to-use matches
- `get_matching_statistics()` - Overall statistics

## Daily Workflow

### Recommended Sequence
1. **Sync Sample Applications** (morning)
   ```bash
   python manage.py sync_sample_applications
   ```

2. **Sync Campaign Products** (after sample apps)
   ```bash
   python manage.py sync_campaign_products
   ```

3. **Match Sample Products** (after both syncs)
   ```bash
   python manage.py match_sample_products
   ```

### Automation Example
```bash
#!/bin/bash
# Daily sync script (run at 3 AM)

echo "Starting daily TikTok sync..."

# 1. Sync sample applications
python manage.py sync_sample_applications
if [ $? -ne 0 ]; then
    echo "Sample applications sync failed"
    exit 1
fi

# 2. Sync campaign products  
python manage.py sync_campaign_products
if [ $? -ne 0 ]; then
    echo "Campaign products sync failed"
    exit 1
fi

# 3. Match sample products
python manage.py match_sample_products
if [ $? -ne 0 ]; then
    echo "Sample product matching failed"
    exit 1
fi

echo "Daily sync completed successfully"
```

## Use Cases

### 1. Creator Notifications
```python
from tiktok.services.sample_product_matching import SampleProductMatchingService

service = SampleProductMatchingService()

# Get matches for a creator
creator_matches = service.get_matches_by_creator("creator_username")

# Notify creator about approved products
approved_matches = [m for m in creator_matches if m.is_approved_product]
for match in approved_matches:
    send_discord_notification(
        discord_id=match.discord_id,
        message=f"Your sample request for {match.product_name} was approved!"
    )
```

### 2. Commission Analysis
```python
# Find matches with commission rate differences
matches = SampleProductMatch.objects.filter(
    sample_commission_rate__isnull=False,
    campaign_total_commission_rate__isnull=False
)

for match in matches:
    diff = match.commission_rate_difference
    if diff and not diff.startswith('-'):
        print(f"Higher sample rate: {match.creator} - {match.product_name} ({diff})")
```

### 3. Inventory Tracking
```python
# Find matches for products with low inventory
low_inventory_matches = SampleProductMatch.objects.filter(
    is_available=True,
    inventory__lt=10,
    match_status='ACTIVE'
)

for match in low_inventory_matches:
    print(f"Low inventory alert: {match.product_name} ({match.inventory} left)")
```

## Django Admin Interface

### Features
- **List View**: Creator, product, commission rates, match status
- **Filters**: Match status, review status, availability, shop, date
- **Search**: Creator, Discord ID, product ID, product name
- **Custom Display**: Commission differences, match age, formatted prices
- **Actions**: Mark as active/inactive, bulk operations

### Access
Navigate to `/admin/` → TikTok → Sample product matches

## Error Handling

### Common Issues
1. **No Campaign Products**: Sample apps exist but no campaign products synced
2. **Product ID Mismatch**: Sample product ID doesn't match any campaign product
3. **Missing Creator Info**: Sample application missing creator or Discord ID
4. **Duplicate Matches**: Same sample app matched multiple times (handled automatically)

### Monitoring
- Match success rates tracked in API responses
- Detailed error logging with context
- Statistics show overall system health
- Admin interface for manual review

## Performance Considerations

### Optimization
- Database indexes on product IDs for fast lookups
- Batch processing with transactions
- Update-or-create logic prevents duplicates
- Efficient queries with select_related/prefetch_related

### Scalability
- Handles thousands of sample applications
- Processes multiple matches per application
- Optimized for daily batch processing
- Can be limited for testing/debugging

## Integration Points

### Dependencies
- **NewSampleApplication**: Source of sample requests
- **CampaignProduct**: Product catalog for matching
- **Sample Applications Sync**: Must run before matching
- **Campaign Products Sync**: Must run before matching

### Related Systems
- **Creator Notifications**: Use matches for Discord alerts
- **Commission Tracking**: Analyze rate differences
- **Inventory Management**: Monitor product availability
- **Sample Fulfillment**: Track sample requests and approvals

## Testing

### Test Commands
```bash
# Test with dry run
python manage.py match_sample_products --dry-run --verbose

# Test with limited data
python manage.py match_sample_products --limit 5 --verbose

# Test API endpoint
curl -X POST 'http://localhost:8000/v1/tiktok/partner/campaigns/products/match-samples/?limit=5'
```

### Manual Testing
1. Ensure sample applications exist in database
2. Ensure campaign products exist in database
3. Run matching command with verbose output
4. Check Django admin for created matches
5. Verify match data accuracy

## Monitoring & Alerts

### Key Metrics
- **Match Rate**: Percentage of sample apps that find matches
- **Processing Time**: How long matching takes
- **Error Rate**: Failed matches vs successful matches
- **Creator Coverage**: How many creators have matches

### Health Checks
```python
def check_matching_health():
    from datetime import timedelta
    from django.utils import timezone
    
    # Check if matches were created recently
    recent_matches = SampleProductMatch.objects.filter(
        match_date__gte=timezone.now() - timedelta(hours=25)
    ).count()
    
    return {
        'status': 'healthy' if recent_matches > 0 else 'stale',
        'recent_matches': recent_matches,
        'total_matches': SampleProductMatch.objects.count()
    }
```

The sample product matching system provides a complete solution for connecting creator sample requests with your product catalog, enabling automated notifications, commission tracking, and inventory management! 🎯
