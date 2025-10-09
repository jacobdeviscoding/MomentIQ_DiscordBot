#!/usr/bin/env python3
"""
Test script to verify the sample product matching system works correctly.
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
    print("\n🧪 Testing SampleProductMatch model imports...")
    from tiktok.models import SampleProductMatch, NewSampleApplication, CampaignProduct
    from tiktok.services.sample_product_matching import SampleProductMatchingService
    from tiktok.handlers.campaigns import CampaignHandler
    from api.v1.tiktok.partner.campaigns import MatchSampleProductsView
    print("✅ All imports successful")
    
    # Test model fields
    print("\n📊 SampleProductMatch model fields:")
    for field in SampleProductMatch._meta.fields:
        print(f"  - {field.name}: {field.__class__.__name__}")
    
    # Test model properties
    print("\n🔧 Testing model properties...")
    # Create a test instance (without saving to DB)
    test_match = SampleProductMatch(
        creator="test_creator",
        discord_id="123456789",
        sample_application_id="sample_123",
        sample_product_id="product_456",
        campaign_id="campaign_789",
        product_id="product_456",
        product_name="Test Product Name",
        shop_name="Test Shop",
        sample_commission_rate=2500,  # 25.00%
        campaign_total_commission_rate=2200,  # 22.00%
        review_status="APPROVED",
        is_available=True,
        lowest_price_amount="10.99",
        lowest_price_currency="USD",
        highest_price_amount="15.99",
        highest_price_currency="USD",
        inventory=50,
        sample_quota=10
    )
    
    print(f"  - lowest_price_formatted: {test_match.lowest_price_formatted}")
    print(f"  - highest_price_formatted: {test_match.highest_price_formatted}")
    print(f"  - sample_commission_percentage_calculated: {test_match.sample_commission_percentage_calculated}")
    print(f"  - campaign_total_commission_percentage: {test_match.campaign_total_commission_percentage}")
    print(f"  - commission_rate_difference: {test_match.commission_rate_difference}")
    print(f"  - is_approved_product: {test_match.is_approved_product}")
    print(f"  - is_available_product: {test_match.is_available_product}")
    print(f"  - has_sample_quota: {test_match.has_sample_quota}")
    
    # Test service methods exist
    print("\n🧪 Testing SampleProductMatchingService methods...")
    service = SampleProductMatchingService()
    service_methods = [
        'match_new_sample_applications',
        'get_matches_by_creator',
        'get_matches_by_discord_id',
        'get_active_matches',
        'get_matches_by_campaign',
        'get_matches_by_shop',
        'get_approved_available_matches',
        'get_matching_statistics',
        'cleanup_old_matches'
    ]
    
    for method_name in service_methods:
        if hasattr(service, method_name):
            print(f"  ✅ {method_name} method exists")
        else:
            print(f"  ❌ {method_name} method NOT FOUND")
    
    # Test handler method exists
    print("\n🧪 Testing CampaignHandler.match_sample_products method...")
    handler = CampaignHandler()
    if hasattr(handler, 'match_sample_products'):
        print("✅ match_sample_products method exists in CampaignHandler")
    else:
        print("❌ match_sample_products method NOT FOUND in CampaignHandler")
    
    # Test View class exists
    print("\n🧪 Testing MatchSampleProductsView...")
    view = MatchSampleProductsView()
    if hasattr(view, 'post'):
        print("✅ MatchSampleProductsView.post method exists")
    else:
        print("❌ MatchSampleProductsView.post method NOT FOUND")
    
    # Test management command exists
    print("\n🧪 Testing Django management command...")
    from django.core.management import get_commands
    commands = get_commands()
    
    if 'match_sample_products' in commands:
        print("✅ match_sample_products management command found")
    else:
        print("❌ match_sample_products management command NOT FOUND")
    
    # Check database table info
    print("\n📋 Database table information:")
    print(f"  - Table name: {SampleProductMatch._meta.db_table}")
    print(f"  - Unique constraints: {[str(constraint) for constraint in SampleProductMatch._meta.constraints]}")
    print(f"  - Indexes: {len(SampleProductMatch._meta.indexes)} custom indexes")
    
    # Check database status
    print("\n📊 Database status:")
    try:
        sample_app_count = NewSampleApplication.objects.count()
        campaign_product_count = CampaignProduct.objects.count()
        match_count = SampleProductMatch.objects.count()
        
        print(f"  - Sample applications in database: {sample_app_count}")
        print(f"  - Campaign products in database: {campaign_product_count}")
        print(f"  - Existing matches in database: {match_count}")
        
        if sample_app_count > 0 and campaign_product_count > 0:
            print("✅ Ready for matching - both sample apps and products available")
            
            # Show sample data
            sample_apps = list(NewSampleApplication.objects.values_list('sample_product_id', 'creator')[:3])
            print("📋 Sample applications:")
            for product_id, creator in sample_apps:
                print(f"  - {creator}: {product_id}")
            
            sample_products = list(CampaignProduct.objects.values_list('product_id', 'name')[:3])
            print("📦 Campaign products:")
            for product_id, name in sample_products:
                print(f"  - {product_id}: {name[:50]}...")
                
            # Check for potential matches
            potential_matches = 0
            for product_id, creator in sample_apps:
                matching_products = CampaignProduct.objects.filter(product_id=product_id).count()
                if matching_products > 0:
                    potential_matches += matching_products
                    print(f"  🎯 Potential match: {creator} -> {product_id} ({matching_products} products)")
            
            if potential_matches > 0:
                print(f"✅ Found {potential_matches} potential matches!")
            else:
                print("⚠️ No potential matches found - product IDs don't overlap")
                
        elif sample_app_count == 0:
            print("⚠️ No sample applications in database - sync sample applications first")
        elif campaign_product_count == 0:
            print("⚠️ No campaign products in database - sync campaign products first")
        else:
            print("⚠️ Missing data for matching")
            
    except Exception as db_error:
        print(f"⚠️ Database check failed (migrations may not be applied): {db_error}")
    
    # Test service statistics (if matches exist)
    print("\n📊 Testing service statistics...")
    try:
        stats = service.get_matching_statistics()
        print("✅ Statistics method works:")
        for key, value in stats.items():
            print(f"  - {key}: {value}")
    except Exception as stats_error:
        print(f"⚠️ Statistics test failed: {stats_error}")
    
    print("\n🎉 Sample product matching system test completed!")
    print("\n📋 API Endpoint Information:")
    print("  Match Sample Products URL: /v1/tiktok/partner/campaigns/products/match-samples/")
    print("  Method: POST")
    print("  Parameters: limit (optional)")
    print("  Description: Matches sample applications with campaign products")
    
    print("\n📝 Usage Steps:")
    print("1. Apply migration: python manage.py migrate tiktok 0015_add_sample_product_match_model")
    print("2. Sync sample applications: python manage.py sync_sample_applications")
    print("3. Sync campaign products: python manage.py sync_campaign_products")
    print("4. Test matching: python manage.py match_sample_products --dry-run --verbose")
    print("5. Run actual matching: python manage.py match_sample_products --verbose")
    print("6. Check results: /admin/ -> TikTok -> Sample product matches")
    print("7. Use API: POST /v1/tiktok/partner/campaigns/products/match-samples/")
    
    print("\n🔄 Daily Workflow:")
    print("1. Morning: Sync sample applications (new requests)")
    print("2. Morning: Sync campaign products (latest product data)")
    print("3. Morning: Match sample products (create matches)")
    print("4. Use matches for creator notifications, commission tracking, etc.")
    
except Exception as e:
    print(f"❌ Test failed: {e}")
    import traceback
    traceback.print_exc()
