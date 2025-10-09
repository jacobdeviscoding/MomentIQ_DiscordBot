# Automatic Affiliate Link Generation System

## Overview
This system automatically generates TikTok affiliate partner campaign product links when campaign commission rates are higher than sample commission rates. It uses the higher commission rate to maximize creator earnings.

## How It Works

### 1. Commission Rate Comparison
- System compares `sample_commission_rate` vs `campaign_total_commission_rate`
- When campaign rate > sample rate, triggers affiliate link generation
- Uses the higher campaign commission rate for better earnings

### 2. Automatic Generation
- **During Matching**: Links generated automatically when sample products are matched
- **Batch Processing**: Generate links for all existing matches with better rates
- **API Integration**: Uses TikTok Partner API to generate promotion links

### 3. Link Storage
- Stores generated links in `AffiliateLink` model
- Tracks commission rates, usage statistics, and metadata
- Prevents duplicate links with unique constraints

## Database Model: AffiliateLink

### Key Fields
- **Product Info**: `product_id`, `campaign_id`, `product_name`, `shop_name`
- **Creator Info**: `creator`, `discord_id`
- **Commission Rates**: `sample_commission_rate`, `campaign_commission_rate`, `used_commission_rate`
- **Link Data**: `affiliate_link`, `link_id`, `link_status`
- **Usage Stats**: `usage_count`, `last_used_at`, `generated_at`
- **References**: `sample_product_match` (foreign key)

### Properties
- `commission_improvement` - How much better the used rate is
- `used_commission_percentage` - Formatted commission rate
- `days_since_generated` - Age of the link
- `is_active` - Link status check

## TikTok API Integration

### Generate Affiliate Link Endpoint
```
POST /affiliate_partner/202405/campaigns/{campaign_id}/products/{product_id}/promotion_link/generate
```

**Request:**
```json
{
  "creator_commission_rate": 1000  // 10.00%
}
```

**Response:**
```json
{
  "code": 0,
  "message": "Success",
  "data": {
    "promotion_link": "https://tiktok.com/...",
    "link_id": "link_123456"
  }
}
```

## Service: AffiliateLinkService

### Key Methods

#### `generate_links_for_better_commissions(limit=None)`
- Finds matches where campaign commission > sample commission
- Generates affiliate links using higher commission rates
- Returns generation statistics

#### Query Methods
- `get_links_by_creator(creator)` - Links for specific creator
- `get_links_by_discord_id(discord_id)` - Links by Discord ID
- `get_active_links()` - All active links
- `get_high_commission_links(min_rate)` - High commission links
- `get_link_statistics()` - Overall statistics

## Automatic Triggers

### 1. During Sample Product Matching
When `SampleProductMatchingService` creates matches:
```python
# Automatically checks and generates links
if campaign_commission > sample_commission:
    generate_affiliate_link(higher_commission_rate)
```

### 2. Batch Processing
```bash
# Generate links for all eligible matches
python manage.py generate_affiliate_links
```

### 3. Scheduled Processing
```bash
# Daily cron job after matching
0 4 * * * python manage.py generate_affiliate_links
```

## Management Command

### Basic Usage
```bash
# Generate links for all eligible matches
python manage.py generate_affiliate_links

# Verbose output
python manage.py generate_affiliate_links --verbose

# Test without generating
python manage.py generate_affiliate_links --dry-run

# Limit processing
python manage.py generate_affiliate_links --limit 10

# Clean up old links
python manage.py generate_affiliate_links --cleanup-old 90
```

## Example Workflow

### Daily Process
1. **Sample Applications Sync** - Get new sample requests
2. **Campaign Products Sync** - Get latest product data
3. **Sample Product Matching** - Match requests with products
4. **Automatic Link Generation** - Generate links for better commissions

### Example Scenario
```
Creator: john_creator
Sample Commission: 15.00%
Campaign Commission: 22.00%
→ Generates affiliate link with 22.00% commission (+7.00% improvement)
```

## Use Cases

### 1. Creator Notifications
```python
from tiktok.services.affiliate_links import AffiliateLinkService

service = AffiliateLinkService()
creator_links = service.get_links_by_creator("john_creator")

for link in creator_links:
    send_discord_message(
        discord_id=link.discord_id,
        message=f"🎉 Better commission available! Use this link for {link.used_commission_percentage}: {link.affiliate_link}"
    )
```

### 2. Commission Analysis
```python
# Find high-value links
high_commission_links = service.get_high_commission_links(min_commission_rate=2500)  # 25%+

for link in high_commission_links:
    print(f"{link.creator}: {link.product_name} - {link.used_commission_percentage} ({link.commission_improvement} better)")
```

### 3. Usage Tracking
```python
# Track link usage
link = AffiliateLink.objects.get(id=123)
link.mark_as_used()  # Increments usage_count, updates last_used_at
```

## Django Admin Interface

### Features
- **List View**: Creator, product, commission rates, usage stats
- **Filters**: Link status, shop, commission rates, dates
- **Search**: Creator, product, link content
- **Custom Actions**: Mark as used, activate/deactivate
- **Commission Analysis**: Shows improvement over sample rates

### Access
Navigate to `/admin/` → TikTok → Affiliate links

## Performance & Optimization

### Automatic Generation
- Triggered during matching process (real-time)
- Uses database transactions for consistency
- Prevents duplicate links with unique constraints

### Batch Processing
- Processes matches in batches
- Handles API rate limits and timeouts
- Comprehensive error handling and logging

### Database Optimization
- Indexes on creator, product, commission rates
- Unique constraints prevent duplicates
- Efficient queries for common operations

## Error Handling

### Common Issues
1. **TikTok API Errors**: Rate limits, authentication issues
2. **Missing Commission Data**: Sample or campaign rates not available
3. **Duplicate Links**: Handled by unique constraints
4. **Network Timeouts**: Retry logic and error logging

### Monitoring
- Detailed logging for all operations
- Success/failure statistics
- Error tracking with context
- Admin interface for manual review

## Integration Points

### Dependencies
- **SampleProductMatch**: Source of commission comparisons
- **TikTok Partner API**: Link generation endpoint
- **Partner Authentication**: Required for API access
- **Creator Matchmaking Cipher**: Required for API calls

### Related Systems
- **Sample Product Matching**: Triggers automatic generation
- **Creator Notifications**: Uses generated links
- **Commission Tracking**: Monitors link performance
- **Analytics**: Tracks usage and earnings

## Security & Best Practices

### Link Management
- Links have status tracking (ACTIVE/INACTIVE)
- Usage statistics for monitoring
- Cleanup commands for old links
- Admin controls for link management

### API Security
- Uses signed URLs for TikTok API
- Partner authentication tokens
- Request/response logging for debugging
- Error handling without exposing sensitive data

## Testing & Validation

### Test Commands
```bash
# Test with dry run
python manage.py generate_affiliate_links --dry-run --verbose

# Test with limited data
python manage.py generate_affiliate_links --limit 5 --verbose
```

### Validation Checks
- Commission rate comparisons
- Link generation success
- Database record creation
- Usage tracking accuracy

## Monitoring & Analytics

### Key Metrics
- **Generation Rate**: Links generated vs eligible matches
- **Commission Improvement**: Average improvement over sample rates
- **Usage Statistics**: How often links are used
- **Creator Adoption**: Which creators use the links

### Health Checks
```python
def check_affiliate_links_health():
    from tiktok.models import AffiliateLink
    from datetime import timedelta
    from django.utils import timezone
    
    recent_links = AffiliateLink.objects.filter(
        generated_at__gte=timezone.now() - timedelta(hours=25)
    ).count()
    
    return {
        'status': 'healthy' if recent_links > 0 else 'stale',
        'recent_links': recent_links,
        'total_active_links': AffiliateLink.objects.filter(link_status='ACTIVE').count()
    }
```

The affiliate link generation system provides automatic optimization of creator commissions, ensuring they always get the best available rates! 🚀
