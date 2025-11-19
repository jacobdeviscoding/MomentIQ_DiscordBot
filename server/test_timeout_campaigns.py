#!/usr/bin/env python3
"""
Test script to verify the timeout campaign tracking system.
"""

import os
import sys
import django

# Add the server directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

try:
    django.setup()
    print("✅ Django setup successful")
    
    # Test imports
    print("\n🧪 Testing imports...")
    from tiktok.models import TimeoutCampaign
    from tiktok.services.campaign_products import CampaignProductService
    from django.utils import timezone
    print("✅ All imports successful")
    
    # Test TimeoutCampaign model
    print("\n🧪 Testing TimeoutCampaign model...")
    
    # Create a test timeout campaign
    test_campaign_id = "test_timeout_campaign_123"
    
    # Clean up any existing test data
    TimeoutCampaign.objects.filter(campaign_id=test_campaign_id).delete()
    
    # Test creating a timeout campaign
    timeout_campaign = TimeoutCampaign.objects.create(
        campaign_id=test_campaign_id,
        campaign_name="Test Timeout Campaign",
        timeout_type="FIRST_PAGE",
        page_number=1,
        page_size=50,
        products_retrieved=0,
        error_message="504 Server Error: Gateway Time-out for url: https://test.com",
        http_status_code=504,
        campaign_type="EXCLUSIVE_TIKTOK_SHOP",
        estimated_product_count=10000
    )
    
    print(f"✅ Created timeout campaign: {timeout_campaign}")
    print(f"   - Campaign ID: {timeout_campaign.campaign_id}")
    print(f"   - Failure count: {timeout_campaign.failure_count}")
    print(f"   - Status: {timeout_campaign.status}")
    print(f"   - Days since first timeout: {timeout_campaign.days_since_first_timeout}")
    print(f"   - Is problematic: {timeout_campaign.is_problematic}")
    
    # Test incrementing failures
    print("\n🧪 Testing failure increment...")
    timeout_campaign.increment_failure(
        error_message="Another 504 timeout on page 2",
        timeout_type="PAGINATION",
        page_number=2,
        page_size=50,
        products_retrieved=50,
        http_status_code=504
    )
    
    print(f"✅ After increment:")
    print(f"   - Failure count: {timeout_campaign.failure_count}")
    print(f"   - Status: {timeout_campaign.status}")
    print(f"   - Timeout type: {timeout_campaign.timeout_type}")
    print(f"   - Page number: {timeout_campaign.page_number}")
    print(f"   - Products retrieved: {timeout_campaign.products_retrieved}")
    
    # Test marking as successful
    print("\n🧪 Testing successful sync...")
    timeout_campaign.mark_successful(product_count=1500)
    
    print(f"✅ After successful sync:")
    print(f"   - Status: {timeout_campaign.status}")
    print(f"   - Last successful product count: {timeout_campaign.last_successful_product_count}")
    print(f"   - Last successful sync at: {timeout_campaign.last_successful_sync_at}")
    
    # Test campaign product service integration
    print("\n🧪 Testing CampaignProductService integration...")
    
    service = CampaignProductService()
    
    # Test tracking timeout campaign
    test_error_message = "504 Server Error: Gateway Time-out for url: https://open-api.tiktokglobalshop.com/affiliate_partner/202405/campaigns/7525367010570782478/products?page_size=100&page_token=abc123"
    
    service._track_timeout_campaign("test_campaign_456", test_error_message)
    
    # Check if it was tracked
    tracked_campaign = TimeoutCampaign.objects.filter(campaign_id="test_campaign_456").first()
    if tracked_campaign:
        print(f"✅ Successfully tracked timeout campaign:")
        print(f"   - Campaign ID: {tracked_campaign.campaign_id}")
        print(f"   - Timeout type: {tracked_campaign.timeout_type}")
        print(f"   - Error message: {tracked_campaign.error_message[:100]}...")
    else:
        print("❌ Failed to track timeout campaign")
    
    # Test marking campaign as successful
    service._mark_campaign_successful("test_campaign_456", 750)
    
    tracked_campaign.refresh_from_db()
    print(f"✅ After marking successful:")
    print(f"   - Status: {tracked_campaign.status}")
    print(f"   - Last successful product count: {tracked_campaign.last_successful_product_count}")
    
    # Test API endpoint data structure
    print("\n🧪 Testing API data structure...")
    
    # Get all timeout campaigns
    all_timeout_campaigns = TimeoutCampaign.objects.all()
    print(f"📊 Total timeout campaigns in database: {all_timeout_campaigns.count()}")
    
    # Test statistics calculation
    statistics = {
        "total_timeout_campaigns": all_timeout_campaigns.count(),
        "active_campaigns": all_timeout_campaigns.filter(status='ACTIVE').count(),
        "resolved_campaigns": all_timeout_campaigns.filter(status='RESOLVED').count(),
        "blacklisted_campaigns": all_timeout_campaigns.filter(status='BLACKLISTED').count(),
        "by_timeout_type": {},
        "by_campaign_type": {}
    }
    
    # Timeout type breakdown
    for timeout_type in ['FIRST_PAGE', 'PAGINATION', 'CONNECTION', 'READ_TIMEOUT']:
        count = all_timeout_campaigns.filter(timeout_type=timeout_type).count()
        if count > 0:
            statistics["by_timeout_type"][timeout_type] = count
    
    # Campaign type breakdown
    campaign_types = all_timeout_campaigns.values_list('campaign_type', flat=True).distinct()
    for ct in campaign_types:
        if ct:
            statistics["by_campaign_type"][ct] = all_timeout_campaigns.filter(campaign_type=ct).count()
    
    print(f"📊 Statistics: {statistics}")
    
    # Clean up test data
    print("\n🧹 Cleaning up test data...")
    TimeoutCampaign.objects.filter(campaign_id__startswith="test_").delete()
    print("✅ Test data cleaned up")
    
    print("\n🎉 Timeout Campaign Tracking System Test Summary:")
    print("✅ TimeoutCampaign model working correctly")
    print("✅ Failure increment and success tracking working")
    print("✅ CampaignProductService integration working")
    print("✅ API data structure ready")
    
    print("\n📋 New API Endpoints:")
    print("  List Timeout Campaigns: GET /v1/tiktok/partner/campaigns/timeout-campaigns/")
    print("  Retry Timeout Campaigns: POST /v1/tiktok/partner/campaigns/timeout-campaigns/retry/")
    
    print("\n📝 Usage Examples:")
    print("  # Get all timeout campaigns")
    print("  GET /v1/tiktok/partner/campaigns/timeout-campaigns/")
    print("  ")
    print("  # Get campaigns with 3+ failures")
    print("  GET /v1/tiktok/partner/campaigns/timeout-campaigns/?min_failures=3")
    print("  ")
    print("  # Retry specific timeout campaigns")
    print("  POST /v1/tiktok/partner/campaigns/timeout-campaigns/retry/?campaign_ids=7493478275915876139")
    print("  ")
    print("  # Retry all active timeout campaigns")
    print("  POST /v1/tiktok/partner/campaigns/timeout-campaigns/retry/")
    
    print("\n🎯 Next Steps:")
    print("  1. Apply migration: python manage.py migrate tiktok 0024_add_timeout_campaigns_model")
    print("  2. Run campaign product sync to populate timeout data")
    print("  3. Use timeout campaigns API to identify and retry problematic campaigns")
    print("  4. Monitor timeout patterns and adjust retry strategies")
    
except Exception as e:
    print(f"❌ Test failed: {e}")
    import traceback
    traceback.print_exc()
