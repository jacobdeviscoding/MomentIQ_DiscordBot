#!/usr/bin/env python3
"""
Test the new Sync All Campaigns API endpoint

This script tests the new POST /v1/tiktok/partner/campaigns/sync-all/ endpoint
"""

import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from tiktok.models import Campaign
from tiktok.handlers.campaigns import CampaignHandler
from django.test import RequestFactory
from django.utils import timezone


def test_sync_all_campaigns_endpoint():
    """Test the sync_all_campaigns endpoint functionality."""
    print("🧪 Testing Sync All Campaigns API Endpoint")
    print("=" * 50)
    
    # Check initial state
    initial_count = Campaign.objects.count()
    print(f"📊 Initial campaigns in database: {initial_count}")
    
    # Create a mock request
    factory = RequestFactory()
    request = factory.post('/v1/tiktok/partner/campaigns/sync-all/')
    request.data = {}
    
    # Test the handler
    handler = CampaignHandler()
    
    print(f"\n🚀 Testing sync_all_campaigns handler...")
    print(f"⏰ Started at: {timezone.now()}")
    
    try:
        # Call the handler method
        response = handler.sync_all_campaigns(request)
        
        print(f"⏰ Completed at: {timezone.now()}")
        
        # Check response
        if hasattr(response, 'data') and response.data.get('success'):
            print(f"✅ Handler returned success response")
            
            data = response.data.get('data', {})
            print(f"\n📊 Response Data:")
            print(f"   Campaigns deleted: {data.get('campaigns_deleted', 0)}")
            print(f"   Campaigns fetched: {data.get('campaigns_fetched', 0)}")
            print(f"   Campaigns saved: {data.get('campaigns_saved', 0)}")
            print(f"   Campaigns updated: {data.get('campaigns_updated', 0)}")
            print(f"   Campaigns skipped: {data.get('campaigns_skipped', 0)}")
            print(f"   Duration: {data.get('duration_seconds', 0):.2f} seconds")
            
            # Show source results
            source_results = data.get('source_results', [])
            if source_results:
                print(f"\n📋 Source Results:")
                for source in source_results:
                    status_icon = "✅" if source.get('status') == 'success' else "⚠️" if source.get('status') == 'no_data' else "❌"
                    print(f"   {status_icon} {source.get('source', 'Unknown')}: {source.get('count', 0)} campaigns")
                    if source.get('error'):
                        print(f"      Error: {source.get('error')}")
                    elif source.get('message') and source.get('status') != 'success':
                        print(f"      Message: {source.get('message')}")
            
            # Check final database state
            final_count = Campaign.objects.count()
            print(f"\n📊 Final campaigns in database: {final_count}")
            
            if final_count > 0:
                print(f"✅ Database updated successfully")
                
                # Show some sample campaigns
                recent_campaigns = Campaign.objects.order_by('-created_at')[:3]
                print(f"\n📋 Sample campaigns:")
                for campaign in recent_campaigns:
                    print(f"   • {campaign.name} ({campaign.campaign_id}) - {campaign.status}")
            else:
                print(f"⚠️ No campaigns in database after sync")
            
        else:
            print(f"❌ Handler returned error response")
            if hasattr(response, 'data'):
                print(f"   Response: {response.data}")
            else:
                print(f"   Response: {response}")
        
        return response
        
    except Exception as e:
        print(f"❌ Handler failed with exception: {e}")
        import traceback
        print(f"🔍 Full traceback:")
        traceback.print_exc()
        return None


def test_api_imports():
    """Test that all API components can be imported."""
    print("\n🧪 Testing API Component Imports")
    print("-" * 30)
    
    try:
        print("1. Testing handler import...")
        from tiktok.handlers.campaigns import CampaignHandler
        handler = CampaignHandler()
        if hasattr(handler, 'sync_all_campaigns'):
            print("   ✅ CampaignHandler.sync_all_campaigns method exists")
        else:
            print("   ❌ CampaignHandler.sync_all_campaigns method NOT FOUND")
    except Exception as e:
        print(f"   ❌ Handler import failed: {e}")
    
    try:
        print("2. Testing API view import...")
        from api.v1.tiktok.partner.campaigns import SyncAllCampaignsView
        view = SyncAllCampaignsView()
        if hasattr(view, 'post'):
            print("   ✅ SyncAllCampaignsView.post method exists")
        else:
            print("   ❌ SyncAllCampaignsView.post method NOT FOUND")
    except Exception as e:
        print(f"   ❌ API view import failed: {e}")
    
    try:
        print("3. Testing URL patterns import...")
        from api.v1.tiktok.partner.urls import urlpatterns
        sync_url_found = any('sync-all' in str(pattern.pattern) for pattern in urlpatterns)
        if sync_url_found:
            print("   ✅ sync-all URL pattern found")
        else:
            print("   ❌ sync-all URL pattern NOT FOUND")
        print(f"   📋 Total URL patterns: {len(urlpatterns)}")
    except Exception as e:
        print(f"   ❌ URL patterns import failed: {e}")
    
    try:
        print("4. Testing campaign service import...")
        from tiktok.services.campaigns import CampaignService
        service = CampaignService()
        if hasattr(service, 'save_campaigns_from_api'):
            print("   ✅ CampaignService.save_campaigns_from_api method exists")
        else:
            print("   ❌ CampaignService.save_campaigns_from_api method NOT FOUND")
    except Exception as e:
        print(f"   ❌ Campaign service import failed: {e}")


def main():
    """Run all tests."""
    try:
        # Test imports first
        test_api_imports()
        
        # Test the actual endpoint
        result = test_sync_all_campaigns_endpoint()
        
        print(f"\n🎯 Test Summary")
        print("=" * 20)
        
        if result and hasattr(result, 'data') and result.data.get('success'):
            print("✅ Sync All Campaigns API endpoint is working correctly!")
            print("\n📋 Next Steps:")
            print("   • Test the endpoint via Swagger UI")
            print("   • Use POST /v1/tiktok/partner/campaigns/sync-all/")
            print("   • Monitor the response for campaign sync results")
        else:
            print("❌ Sync All Campaigns API endpoint has issues")
            print("\n📋 Troubleshooting:")
            print("   • Check TikTok API credentials")
            print("   • Verify partner authentication")
            print("   • Check network connectivity")
            print("   • Review error logs above")
        
        print(f"\n🔧 API Endpoint Details:")
        print("   • Method: POST")
        print("   • URL: /v1/tiktok/partner/campaigns/sync-all/")
        print("   • Body: {} (empty JSON)")
        print("   • Auth: Partner authentication required")
        
    except KeyboardInterrupt:
        print(f"\n⚠️ Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
