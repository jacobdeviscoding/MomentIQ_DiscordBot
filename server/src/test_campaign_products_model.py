#!/usr/bin/env python3
"""
Test script to verify the new CampaignProduct model and service work correctly.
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
    print("\n🧪 Testing CampaignProduct model imports...")
    from tiktok.models import CampaignProduct, Campaign
    from tiktok.services.campaign_products import CampaignProductService
    from tiktok.handlers.campaigns import CampaignHandler
    from api.v1.tiktok.partner.campaigns import SyncAllCampaignProductsView
    print("✅ All imports successful")
    
    # Test model fields
    print("\n📊 CampaignProduct model fields:")
    for field in CampaignProduct._meta.fields:
        print(f"  - {field.name}: {field.__class__.__name__}")
    
    # Test model properties
    print("\n🔧 Testing model properties...")
    # Create a test instance (without saving to DB)
    test_product = CampaignProduct(
        product_id="test_123",
        campaign_id="campaign_456",
        name="Test Product",
        shop_name="test_shop",
        review_status="APPROVED",
        is_available=True,
        lowest_price_amount="10.99",
        lowest_price_currency="USD",
        highest_price_amount="15.99",
        highest_price_currency="USD",
        total_commission_rate=2200,
        inventory=100,
        sku_information_list=[{"sku_id": "123", "sku_name": "Test SKU"}]
    )
    
    print(f"  - lowest_price_formatted: {test_product.lowest_price_formatted}")
    print(f"  - highest_price_formatted: {test_product.highest_price_formatted}")
    print(f"  - commission_rate_percentage: {test_product.commission_rate_percentage}")
    print(f"  - is_approved: {test_product.is_approved}")
    print(f"  - has_inventory: {test_product.has_inventory}")
    print(f"  - sku_count: {test_product.sku_count}")
    
    # Test service methods exist
    print("\n🧪 Testing CampaignProductService methods...")
    service = CampaignProductService()
    service_methods = [
        'save_products_from_api',
        'fetch_and_save_all_campaign_products',
        'get_products_by_campaign',
        'get_products_by_status',
        'get_available_products',
        'get_products_by_shop',
        'get_product_stats'
    ]
    
    for method_name in service_methods:
        if hasattr(service, method_name):
            print(f"  ✅ {method_name} method exists")
        else:
            print(f"  ❌ {method_name} method NOT FOUND")
    
    # Test handler method exists
    print("\n🧪 Testing CampaignHandler.sync_all_campaign_products method...")
    handler = CampaignHandler()
    if hasattr(handler, 'sync_all_campaign_products'):
        print("✅ sync_all_campaign_products method exists in CampaignHandler")
    else:
        print("❌ sync_all_campaign_products method NOT FOUND in CampaignHandler")
    
    # Test View class exists
    print("\n🧪 Testing SyncAllCampaignProductsView...")
    view = SyncAllCampaignProductsView()
    if hasattr(view, 'post'):
        print("✅ SyncAllCampaignProductsView.post method exists")
    else:
        print("❌ SyncAllCampaignProductsView.post method NOT FOUND")
    
    # Check database table info
    print("\n📋 Database table information:")
    print(f"  - Table name: {CampaignProduct._meta.db_table}")
    print(f"  - Unique constraints: {[str(constraint) for constraint in CampaignProduct._meta.constraints]}")
    print(f"  - Indexes: {len(CampaignProduct._meta.indexes)} custom indexes")
    
    # Check if we have any campaigns in the database
    print("\n📊 Database status:")
    try:
        campaign_count = Campaign.objects.count()
        print(f"  - Campaigns in database: {campaign_count}")
        
        if campaign_count > 0:
            sample_campaigns = list(Campaign.objects.values_list('campaign_id', flat=True)[:5])
            print(f"  - Sample campaign IDs: {sample_campaigns}")
        
        product_count = CampaignProduct.objects.count()
        print(f"  - Campaign products in database: {product_count}")
        
    except Exception as db_error:
        print(f"  ⚠️ Database query error (migration may not be applied yet): {db_error}")
    
    print("\n🎉 CampaignProduct model test completed successfully!")
    print("\n📋 API Endpoint Information:")
    print("  Sync All Products URL: /v1/tiktok/partner/campaigns/products/sync-all/")
    print("  Method: POST")
    print("  Description: Fetches products for all campaigns and saves to database")
    print("\n📝 Usage:")
    print("  1. Apply migration: python manage.py migrate tiktok 0014_add_campaign_product_model")
    print("  2. Call sync API: POST /v1/tiktok/partner/campaigns/products/sync-all/")
    print("  3. Check Django admin: /admin/ -> TikTok -> Campaign products")
    
except Exception as e:
    print(f"❌ Test failed: {e}")
    import traceback
    traceback.print_exc()
