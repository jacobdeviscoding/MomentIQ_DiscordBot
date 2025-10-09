#!/bin/bash

echo "🧪 Testing Generate Affiliate Link API"
echo "======================================"

# Test the API endpoint
curl -X POST https://api.bemomentiq.com/v1/tiktok/partner/campaigns/products/generate-affiliate-link/ \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  -d '{
    "campaign_id": "7550709058911618871",
    "product_id": "1729466614083719776",
    "creator_commission_rate": 2500
  }' \
  --verbose

echo ""
echo "🎉 Test completed!"
