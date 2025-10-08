#!/usr/bin/env python3
"""
Test script to verify that the campaigns relative import fix works.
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
    
    # Test the specific import that was failing
    print("Testing PartnerAPI import...")
    from integration.tiktok import PartnerAPI
    print("✓ SUCCESS: PartnerAPI imported successfully!")
    
    # Test instantiation
    print("Testing PartnerAPI instantiation...")
    try:
        api = PartnerAPI()
        print("✓ SUCCESS: PartnerAPI instantiated successfully!")
        
        # Test that the get_campaigns method exists
        if hasattr(api, 'get_campaigns'):
            print("✓ SUCCESS: get_campaigns method exists!")
        else:
            print("❌ ERROR: get_campaigns method not found!")
            
    except Exception as e:
        print(f"❌ ERROR instantiating PartnerAPI: {e}")
        import traceback
        traceback.print_exc()
    
    # Test the CampaignHandler import and instantiation
    print("\nTesting CampaignHandler...")
    from tiktok.handlers.campaigns import CampaignHandler
    print("✓ SUCCESS: CampaignHandler imported successfully!")
    
    try:
        handler = CampaignHandler()
        print("✓ SUCCESS: CampaignHandler instantiated successfully!")
        
        # Test that the get_campaigns method exists
        if hasattr(handler, 'get_campaigns'):
            print("✓ SUCCESS: CampaignHandler.get_campaigns method exists!")
        else:
            print("❌ ERROR: CampaignHandler.get_campaigns method not found!")
            
    except Exception as e:
        print(f"❌ ERROR instantiating CampaignHandler: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n🎉 The relative import issue in campaigns has been fixed!")
    print("You can now restart your Django server and test the endpoint:")
    print("POST /v1/tiktok/partner/campaigns/")
    
except ImportError as e:
    print(f"❌ IMPORT ERROR: {e}")
    print("The relative import issue still exists.")
    import traceback
    traceback.print_exc()
except Exception as e:
    print(f"❌ OTHER ERROR: {e}")
    import traceback
    traceback.print_exc()
