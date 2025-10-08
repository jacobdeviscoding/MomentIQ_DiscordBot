#!/usr/bin/env python3
"""
Debug script to test the campaigns API response and identify the NoneType issue.
"""

import os
import sys
import django
import json

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')

try:
    django.setup()
    print("Django setup successful")
    
    # Test the PartnerAPI get_campaigns method
    print("\nTesting PartnerAPI.get_campaigns()...")
    from integration.tiktok import PartnerAPI
    
    try:
        api = PartnerAPI()
        print("✓ PartnerAPI instantiated successfully")
        
        # Test with minimal parameters
        print("\nCalling get_campaigns with default parameters...")
        result = api.get_campaigns()
        
        print(f"✓ SUCCESS: get_campaigns returned: {type(result)}")
        print(f"Result length: {len(result) if result else 'None'}")
        
        if result:
            print(f"First few items: {result[:2] if len(result) > 0 else 'Empty list'}")
        
    except Exception as e:
        print(f"❌ ERROR in get_campaigns: {e}")
        import traceback
        traceback.print_exc()
        
        # Try to get more details about the error
        print("\n🔍 Debugging the error...")
        
        # Check if partner auth exists
        try:
            from tiktok.services.tiktok_creator import PartnerAuthService
            auth_service = PartnerAuthService()
            auth_info = auth_service.get_partner_auth_info()
            
            if auth_info:
                print(f"✓ Partner auth info exists: {auth_info.shop_name}")
                print(f"  Access token (first 20 chars): {auth_info.access_token[:20]}...")
            else:
                print("❌ No partner auth info found")
                
        except Exception as auth_error:
            print(f"❌ Error checking partner auth: {auth_error}")
        
        # Check if category assets exist
        try:
            from tiktok.services.partner import PartnerService
            partner_service = PartnerService()
            ciphers = partner_service.get_category_ciphers(None)
            
            if ciphers:
                print(f"✓ Category ciphers found: {len(ciphers)} ciphers")
                print(f"  First cipher: {ciphers[0]}")
            else:
                print("❌ No category ciphers found")
                
        except Exception as cipher_error:
            print(f"❌ Error checking category ciphers: {cipher_error}")
    
    print("\n📝 Next steps:")
    print("1. Check the server logs for the detailed response information")
    print("2. Test the endpoint again: POST /v1/tiktok/partner/campaigns/")
    print("3. Look for the debug logs showing the raw TikTok API response")
    
except Exception as e:
    print(f"❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
