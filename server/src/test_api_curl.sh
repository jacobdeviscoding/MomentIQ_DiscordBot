#!/bin/bash

echo "🧪 Testing Generate Affiliate Link API"
echo "======================================"

# Test the API endpoint
curl -X POST https://api.bemomentiq.com/v1/tiktok/partner/campaigns/products/generate-affiliate-link/ \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  -d '{
    "campaign_id": "7373988288167036678",
    "product_id": "1730064726487763199",
    "creator_commission_rate": 2200,
    "creator": "test_creator",
    "discord_id": "123456789012345678",
    "save_to_database": false
  }' \
  --verbose

echo ""
echo "🎉 Test completed!"
