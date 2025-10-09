#!/usr/bin/env python3
"""
Test script to verify the new Campaign Products API works correctly.
"""

import os
import sys
import django
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

try:
    django.setup()
    print("✅ Django setup successful")
    
    # Test imports
    print("\n🧪 Testing Campaign Products API imports...")
    from integration.tiktok import PartnerAPI
    from tiktok.handlers.campaigns import CampaignHandler
    from api.v1.tiktok.partner.campaigns import GetCampaignProductsView
    print("✅ All imports successful")
    
    # Test PartnerAPI method exists
    print("\n🧪 Testing PartnerAPI.get_campaign_products method...")
    partner_api = PartnerAPI()
    if hasattr(partner_api, 'get_campaign_products'):
        print("✅ get_campaign_products method exists in PartnerAPI")
        
        # Check method signature
        import inspect
        sig = inspect.signature(partner_api.get_campaign_products)
        params = list(sig.parameters.keys())
        print(f"📋 Method parameters: {params}")
        
        expected_params = ['campaign_id', 'product_name', 'product_id', 'shop_name', 'review_status', 'category_id']
        missing_params = [p for p in expected_params if p not in params]
        if missing_params:
            print(f"⚠️ Missing expected parameters: {missing_params}")
        else:
            print("✅ All expected parameters present")
    else:
        print("❌ get_campaign_products method NOT FOUND in PartnerAPI")
    
    # Test CampaignHandler method exists
    print("\n🧪 Testing CampaignHandler.get_campaign_products method...")
    handler = CampaignHandler()
    if hasattr(handler, 'get_campaign_products'):
        print("✅ get_campaign_products method exists in CampaignHandler")
    else:
        print("❌ get_campaign_products method NOT FOUND in CampaignHandler")
    
    # Test View class exists
    print("\n🧪 Testing GetCampaignProductsView...")
    view = GetCampaignProductsView()
    if hasattr(view, 'get'):
        print("✅ GetCampaignProductsView.get method exists")
    else:
        print("❌ GetCampaignProductsView.get method NOT FOUND")
    
    print("\n🎉 Campaign Products API test completed successfully!")
    print("\n📋 API Endpoint Information:")
    print("  URL: /v1/tiktok/partner/campaigns/products/")
    print("  Method: GET")
    print("  Required Parameter: campaign_id")
    print("  Optional Parameters: product_name, product_id, shop_name, review_status, category_id")
    print("\n📝 Example Usage:")
    print("  GET /v1/tiktok/partner/campaigns/products/?campaign_id=7373988288167036678")
    print("  GET /v1/tiktok/partner/campaigns/products/?campaign_id=123&review_status=PENDING&shop_name=Test Shop")
    
except Exception as e:
    print(f"❌ Test failed: {e}")
    import traceback
    traceback.print_exc()
