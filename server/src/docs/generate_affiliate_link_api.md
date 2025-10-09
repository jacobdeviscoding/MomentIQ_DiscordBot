# Generate Affiliate Link API

## Overview
The Generate Affiliate Link API allows you to create TikTok affiliate partner campaign product promotion links with custom commission rates for testing and manual link generation.

## API Endpoint
```
POST /v1/tiktok/partner/campaigns/products/generate-affiliate-link/
```

## Swagger Documentation
- **Swagger UI**: `http://localhost:8000/swagger/`
- **Section**: "🔗 Affiliate Links"
- **Operation**: "🔗 Generate Affiliate Link"

## Request Format

### Required Fields
```json
{
  "campaign_id": "7373988288167036678",
  "product_id": "1730064726487763199",
  "creator_commission_rate": 2200
}
```

### Optional Fields
```json
{
  "campaign_id": "7373988288167036678",
  "product_id": "1730064726487763199", 
  "creator_commission_rate": 2200,
  "creator": "john_creator",
  "discord_id": "123456789012345678",
  "save_to_database": true
}
```

### Field Descriptions

| Field | Type | Required | Description | Example |
|-------|------|----------|-------------|---------|
| `campaign_id` | string | Yes | TikTok campaign ID | `"7373988288167036678"` |
| `product_id` | string | Yes | TikTok product ID | `"1730064726487763199"` |
| `creator_commission_rate` | integer | Yes | Commission rate (1000 = 10.00%) | `2200` |
| `creator` | string | No | Creator username for tracking | `"john_creator"` |
| `discord_id` | string | No | Creator Discord ID for tracking | `"123456789012345678"` |
| `save_to_database` | boolean | No | Save link to database | `true` |

### Commission Rate Format
- Use integers where 100 = 1.00%
- Examples:
  - `1000` = 10.00%
  - `1500` = 15.00%
  - `2200` = 22.00%
  - `3500` = 35.00%
- Range: 100 (1.00%) to 5000 (50.00%)

## Response Format

### Success Response (200)
```json
{
  "success": true,
  "message": "Affiliate link generated successfully",
  "data": {
    "affiliate_link": "https://tiktok.com/affiliate/link/...",
    "link_id": "link_123456789",
    "campaign_id": "7373988288167036678",
    "product_id": "1730064726487763199",
    "creator_commission_rate": 2200,
    "commission_percentage": "22.00%",
    "creator": "john_creator",
    "discord_id": "123456789012345678",
    "database_record_id": 123
  },
  "api_response_time": "1.23s",
  "total_response_time": "1.45s",
  "generated_at": "2024-01-15T10:30:00Z"
}
```

### Error Response (400)
```json
{
  "error": "Missing required field: campaign_id"
}
```

### Error Response (500)
```json
{
  "error": "TikTok API error: Invalid campaign_id"
}
```

## Testing in Swagger

### Step 1: Access Swagger UI
1. Go to `http://localhost:8000/swagger/`
2. Find the "🔗 Affiliate Links" section
3. Click on "🔗 Generate Affiliate Link"

### Step 2: Try the API
1. Click "Try it out" button
2. Modify the request body with your test data
3. Click "Execute" to test the API

### Step 3: Example Test Data
```json
{
  "campaign_id": "7373988288167036678",
  "product_id": "1730064726487763199",
  "creator_commission_rate": 2200,
  "creator": "test_creator",
  "discord_id": "123456789012345678",
  "save_to_database": true
}
```

## Use Cases

### 1. Test Link Generation
Generate affiliate links for testing with specific commission rates:
```json
{
  "campaign_id": "7373988288167036678",
  "product_id": "1730064726487763199",
  "creator_commission_rate": 2500,
  "creator": "test_user"
}
```

### 2. High Commission Links
Generate links with higher commission rates for better creator earnings:
```json
{
  "campaign_id": "7373988288167036678",
  "product_id": "1730064726487763199",
  "creator_commission_rate": 3500,
  "creator": "high_earner",
  "save_to_database": true
}
```

### 3. Creator-Specific Links
Generate links for specific creators with tracking:
```json
{
  "campaign_id": "7373988288167036678",
  "product_id": "1730064726487763199",
  "creator_commission_rate": 2200,
  "creator": "john_creator",
  "discord_id": "987654321098765432",
  "save_to_database": true
}
```

## Validation Rules

### Required Field Validation
- `campaign_id`: Must be provided
- `product_id`: Must be provided  
- `creator_commission_rate`: Must be provided

### Commission Rate Validation
- Must be an integer
- Minimum: 100 (1.00%)
- Maximum: 5000 (50.00%)

### Optional Field Defaults
- `creator`: Defaults to "test_creator"
- `discord_id`: Defaults to "000000000000000000"
- `save_to_database`: Defaults to false

## Database Integration

### When `save_to_database: true`
The API will:
1. Try to find existing `SampleProductMatch` for the product and creator
2. If found, create `AffiliateLink` record linked to the match
3. If not found, create standalone `AffiliateLink` record
4. Return `database_record_id` in response

### Database Record Fields
- Product and campaign information
- Creator details (username, Discord ID)
- Commission rates (sample, campaign, used)
- Generated affiliate link and link ID
- Usage statistics and metadata

## Error Handling

### Common Errors
1. **Missing Required Fields**
   ```json
   {"error": "Missing required field: campaign_id"}
   ```

2. **Invalid Commission Rate**
   ```json
   {"error": "creator_commission_rate must be between 100 (1.00%) and 5000 (50.00%)"}
   ```

3. **TikTok API Errors**
   ```json
   {"error": "TikTok API error: Invalid campaign_id"}
   ```

4. **Database Save Errors**
   - API will still return the generated link
   - Database save failure won't fail the entire request
   - Error logged for debugging

## Requirements

### TikTok API Configuration
- Partner authentication must be configured
- Creator matchmaking cipher must be available
- Valid campaign and product IDs from TikTok

### Django Settings
- `TIKTOK_PARTNER_API_KEY` environment variable
- `TIKTOK_PARTNER_ACCESS_TOKEN` environment variable
- Database migrations applied

## Performance

### Response Times
- **API Response Time**: Time for TikTok API call (typically 1-3 seconds)
- **Total Response Time**: Complete request processing time
- **Database Save**: Additional ~100ms if enabled

### Rate Limits
- Follows TikTok Partner API rate limits
- Recommended: Max 10 requests per minute for testing

## Monitoring

### Success Indicators
- `success: true` in response
- Valid `affiliate_link` returned
- `api_response_time` under 5 seconds

### Failure Indicators
- HTTP status codes 400/500
- `error` field in response
- Missing `affiliate_link` in response

## Next Steps

### After Testing
1. **Verify Links**: Test generated affiliate links work
2. **Check Database**: If saved, verify records in Django admin
3. **Integration**: Use API in automated workflows
4. **Monitoring**: Set up logging and error tracking

### Production Usage
1. **Authentication**: Add proper API authentication
2. **Rate Limiting**: Implement request rate limiting
3. **Caching**: Cache frequently requested links
4. **Analytics**: Track link usage and performance

The Generate Affiliate Link API provides a powerful way to create optimized affiliate links with custom commission rates for better creator earnings! 🚀
