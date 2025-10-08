#!/usr/bin/env python3
"""
Test different cipher parameter names to find the correct one for TikTok affiliate partner campaigns.
"""

import os
import sys
import django
import requests
from urllib.parse import urlparse, parse_qs

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')

def test_cipher_parameter(parameter_name, cipher_value):
    """Test a specific cipher parameter name."""
    try:
        django.setup()
        
        from integration.tiktok import PartnerAPI
        from django.conf import settings
        
        # Create PartnerAPI instance
        api = PartnerAPI()
        
        # Build the campaigns URL
        campaigns_url = f"{api.BASE_URL}affiliate_partner/202405/campaigns"
        
        # Build parameters with the test cipher parameter
        additional_params = {
            "page_size": 50,
            "type": "MY_CAMPAIGNS",
            "query_type_filter": "DEFAULT",
            "status": "READY"
        }
        
        if cipher_value:
            additional_params[parameter_name] = cipher_value
        
        # Generate signed URL
        signed_url = api.get_signed_url(
            base_url=campaigns_url,
            additional_params=additional_params,
            shop=False,
        )
        
        # Make the request
        headers = {
            "x-tts-access-token": api.partner_auth_info.access_token,
            "Content-Type": "application/json",
        }
        
        print(f"\n🧪 Testing parameter: {parameter_name}")
        print(f"   URL: {signed_url}")
        
        response = requests.get(url=signed_url, headers=headers, timeout=30)
        
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            json_response = response.json()
            if json_response.get("code") == 0:
                print(f"   ✅ SUCCESS: {parameter_name} works!")
                return True
            else:
                print(f"   ❌ API Error: {json_response.get('message', 'Unknown error')}")
        else:
            json_response = response.json()
            print(f"   ❌ HTTP Error: {json_response.get('message', 'Unknown error')}")
        
        return False
        
    except Exception as e:
        print(f"   ❌ Exception: {e}")
        return False

def main():
    """Test different cipher parameter names."""
    print("🔍 Testing different cipher parameter names for TikTok affiliate partner campaigns...")
    
    try:
        django.setup()
        
        # Get the cipher value from database
        from tiktok.services.partner import PartnerService
        partner_service = PartnerService()
        saved_ciphers = partner_service.get_category_ciphers(None)
        cipher_value = saved_ciphers[0] if saved_ciphers else None
        
        if not cipher_value:
            print("❌ No cipher found in database. Please sync category assets first.")
            return
        
        print(f"Using cipher value: {cipher_value}")
        
        # Test different parameter names
        parameter_names_to_test = [
            "affiliate_partner_cipher",
            "partner_cipher", 
            "cipher",
            "category_cipher",
            "asset_cipher",
            "category_asset_cipher",  # Original parameter name
        ]
        
        successful_params = []
        
        for param_name in parameter_names_to_test:
            if test_cipher_parameter(param_name, cipher_value):
                successful_params.append(param_name)
        
        print(f"\n📊 RESULTS:")
        if successful_params:
            print(f"✅ Working parameters: {successful_params}")
        else:
            print("❌ No working parameters found")
            
        # Also test without any cipher parameter
        print(f"\n🧪 Testing without cipher parameter...")
        if test_cipher_parameter(None, None):
            print("✅ Works without cipher parameter!")
        else:
            print("❌ Doesn't work without cipher parameter")
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
