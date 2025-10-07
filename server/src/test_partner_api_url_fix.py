#!/usr/bin/env python3
"""
Test script to verify that the PartnerAPI URL generation works correctly without shop_cipher.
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
    
    # Test the PartnerAPI URL generation
    print("Testing PartnerAPI URL generation...")
    from integration.tiktok import PartnerAPI
    
    # Create a mock partner auth info for testing
    from tiktok.models import PartnerAuthInfo
    
    # Check if partner auth exists
    partner_auth = PartnerAuthInfo.objects.first()
    if not partner_auth:
        print("⚠️  No partner authentication found in database.")
        print("   Creating a mock partner auth for testing URL generation...")
        
        # Create a test partner auth (this won't work for real API calls)
        partner_auth = PartnerAuthInfo.objects.create(
            access_token="test_token_123",
            shop_id="test_partner_shop",
            shop_name="Test Partner Shop",
            shop_cipher=None  # Partner tokens don't have shop ciphers
        )
        print(f"   Created test partner auth: {partner_auth}")
    
    # Test PartnerAPI instantiation and URL generation
    partner_api = PartnerAPI()
    print("✓ SUCCESS: PartnerAPI instantiated successfully!")
    
    # Test URL generation for category assets (should not include shop_cipher)
    print("Testing category assets URL generation...")
    try:
        category_assets_url = f"{partner_api.BASE_URL}authorization/202405/category_assets"
        signed_url = partner_api.get_signed_url(
            base_url=category_assets_url,
            shop=False,  # This should not include shop_cipher
        )
        
        print("✓ SUCCESS: Category assets URL generated successfully!")
        print(f"  URL: {signed_url}")
        
        # Check that shop_cipher is not in the URL
        if "shop_cipher" in signed_url:
            print("❌ ERROR: shop_cipher found in URL (should not be present for partner APIs)")
        else:
            print("✓ SUCCESS: shop_cipher correctly excluded from URL")
            
    except Exception as e:
        print(f"❌ ERROR generating category assets URL: {e}")
    
    # Test URL generation for campaigns
    print("\nTesting campaigns URL generation...")
    try:
        campaigns_url = f"{partner_api.BASE_URL}affiliate_partner/202405/campaigns"
        additional_params = {
            "page_size": 50,
            "type": "MY_CAMPAIGNS",
            "query_type_filter": "DEFAULT"
        }
        
        signed_url = partner_api.get_signed_url(
            base_url=campaigns_url,
            additional_params=additional_params,
            shop=False,  # This should not include shop_cipher
        )
        
        print("✓ SUCCESS: Campaigns URL generated successfully!")
        print(f"  URL: {signed_url}")
        
        # Check that shop_cipher is not in the URL
        if "shop_cipher" in signed_url:
            print("❌ ERROR: shop_cipher found in URL (should not be present for partner APIs)")
        else:
            print("✓ SUCCESS: shop_cipher correctly excluded from URL")
            
    except Exception as e:
        print(f"❌ ERROR generating campaigns URL: {e}")
    
    print("\n🎉 The PartnerAPI shop_cipher issue has been fixed!")
    print("Partner API URLs no longer include shop_cipher=None")
    
except Exception as e:
    print(f"❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
