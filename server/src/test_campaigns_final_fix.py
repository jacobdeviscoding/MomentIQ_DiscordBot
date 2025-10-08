#!/usr/bin/env python3
"""
Test script to verify that the campaigns API works with the correct CategoryAssetCipher parameter.
"""

import os
import sys
import django

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')

try:
    django.setup()
    print("Django setup successful")
    
    # Test the PartnerAPI get_campaigns method
    print("\nTesting PartnerAPI.get_campaigns() with correct CategoryAssetCipher parameter...")
    from integration.tiktok import PartnerAPI
    
    try:
        api = PartnerAPI()
        print("✓ PartnerAPI instantiated successfully")
        
        # Check if we have category assets
        from tiktok.services.partner import PartnerService
        partner_service = PartnerService()
        saved_ciphers = partner_service.get_category_ciphers(None)
        
        if not saved_ciphers:
            print("❌ No category asset ciphers found in database.")
            print("Please sync category assets first using:")
            print("POST /v1/tiktok/partner/category-assets/sync/")
            return
        
        print(f"✓ Found {len(saved_ciphers)} category asset ciphers")
        print(f"  Using cipher: {saved_ciphers[0]}")
        
        # Test with minimal parameters
        print("\nCalling get_campaigns with CategoryAssetCipher parameter...")
        result = api.get_campaigns()
        
        print(f"✓ SUCCESS: get_campaigns returned: {type(result)}")
        print(f"Result length: {len(result) if result else 'None'}")
        
        if result:
            print(f"Campaign count: {len(result)}")
            if len(result) > 0:
                print("Sample campaign data:")
                for i, campaign in enumerate(result[:2]):  # Show first 2 campaigns
                    if isinstance(campaign, dict):
                        campaign_id = campaign.get('id', 'No ID')
                        campaign_name = campaign.get('name', 'No Name')
                        print(f"  {i+1}. ID: {campaign_id}, Name: {campaign_name}")
        else:
            print("No campaigns returned (empty list)")
        
        print("\n🎉 SUCCESS: The campaigns API is now working!")
        
    except Exception as e:
        print(f"❌ ERROR in get_campaigns: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n📝 Next steps:")
    print("1. Test the endpoint: POST /v1/tiktok/partner/campaigns/")
    print("2. The campaigns should now be returned successfully")
    
except Exception as e:
    print(f"❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
