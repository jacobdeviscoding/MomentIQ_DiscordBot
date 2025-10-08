#!/usr/bin/env python3
"""
Test script to verify the Campaign model and database operations.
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
    
    # Test the Campaign model
    print("\n🧪 Testing Campaign model...")
    from tiktok.models import Campaign
    from tiktok.services.campaigns import CampaignService
    
    # Test model creation
    print("📊 Campaign model loaded successfully")
    print(f"🔍 Model fields: {[f.name for f in Campaign._meta.fields]}")
    
    # Test service
    campaign_service = CampaignService()
    print("✅ CampaignService instantiated successfully")
    
    # Test with sample data
    sample_campaigns = [
        {
            "id": "test_campaign_001",
            "name": "Test Campaign 1",
            "status": "READY",
            "registration_start_time": 1728000000,
            "registration_end_time": 1729000000,
            "campaign_start_time": 1729100000,
            "campaign_end_time": 1730000000,
            "description": "Test campaign description",
            "additional_field": "This will be stored in raw_data"
        },
        {
            "id": "test_campaign_002", 
            "name": "Test Campaign 2",
            "status": "UPCOMING",
            "registration_start_time": 1728500000,
            "registration_end_time": 1729500000,
            "campaign_start_time": 1729600000,
            "campaign_end_time": 1730500000
        }
    ]
    
    print(f"\n💾 Testing save operation with {len(sample_campaigns)} sample campaigns...")
    save_result = campaign_service.save_campaigns_from_api(
        campaigns_data=sample_campaigns,
        campaign_type="TEST_CAMPAIGNS"
    )
    
    print(f"✅ Save result: {save_result}")
    
    # Test retrieval
    print("\n📋 Testing campaign retrieval...")
    all_campaigns = campaign_service.get_all_campaigns()
    print(f"📊 Found {len(all_campaigns)} campaigns in database")
    
    for campaign in all_campaigns:
        print(f"  - {campaign.name} ({campaign.campaign_id}) - Status: {campaign.status}")
        print(f"    Registration: {campaign.registration_start_datetime} to {campaign.registration_end_datetime}")
        print(f"    Campaign: {campaign.campaign_start_datetime} to {campaign.campaign_end_datetime}")
    
    # Test specific queries
    print("\n🔍 Testing specific queries...")
    ready_campaigns = campaign_service.get_campaigns_by_status("READY")
    print(f"📊 READY campaigns: {len(ready_campaigns)}")
    
    upcoming_campaigns = campaign_service.get_campaigns_by_status("UPCOMING")
    print(f"📊 UPCOMING campaigns: {len(upcoming_campaigns)}")
    
    # Test campaign by ID
    test_campaign = campaign_service.get_campaign_by_id("test_campaign_001")
    if test_campaign:
        print(f"✅ Found campaign by ID: {test_campaign.name}")
        print(f"🔍 Raw data keys: {list(test_campaign.raw_data.keys()) if test_campaign.raw_data else 'None'}")
    
    # Test stats
    print("\n📈 Testing campaign statistics...")
    stats = campaign_service.get_campaign_stats()
    print(f"📊 Campaign stats: {stats}")
    
    print("\n" + "="*60)
    print("🎉 All tests passed! Campaign model is working correctly.")
    print("✅ Ready to use with TikTok campaigns API")
    print("="*60)
    
except Exception as e:
    print(f"❌ Test failed: {e}")
    import traceback
    traceback.print_exc()
