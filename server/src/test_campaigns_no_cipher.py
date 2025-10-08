#!/usr/bin/env python3
"""
Test the campaigns API without any cipher parameter to see what happens.
"""

import os
import sys
import django
import requests

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')

try:
    django.setup()
    print("Django setup successful")
    
    from integration.tiktok import PartnerAPI
    
    # Create PartnerAPI instance
    api = PartnerAPI()
    print("✓ PartnerAPI instantiated successfully")
    
    # Build the campaigns URL
    campaigns_url = f"{api.BASE_URL}affiliate_partner/202405/campaigns"
    
    # Test 1: Without any cipher parameter
    print("\n🧪 Test 1: No cipher parameter")
    additional_params = {
        "page_size": 50,
        "type": "MY_CAMPAIGNS",
        "query_type_filter": "DEFAULT",
        "status": "READY"
    }
    
    signed_url = api.get_signed_url(
        base_url=campaigns_url,
        additional_params=additional_params,
        shop=False,
    )
    
    headers = {
        "x-tts-access-token": api.partner_auth_info.access_token,
        "Content-Type": "application/json",
    }
    
    print(f"URL: {signed_url}")
    
    response = requests.get(url=signed_url, headers=headers, timeout=30)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
    
    # Test 2: With minimal parameters (no status filter)
    print("\n🧪 Test 2: Minimal parameters (no status)")
    additional_params = {
        "page_size": 10,
        "type": "MY_CAMPAIGNS"
    }
    
    signed_url = api.get_signed_url(
        base_url=campaigns_url,
        additional_params=additional_params,
        shop=False,
    )
    
    print(f"URL: {signed_url}")
    
    response = requests.get(url=signed_url, headers=headers, timeout=30)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
    
    # Test 3: Try different campaign types
    print("\n🧪 Test 3: Different campaign type")
    additional_params = {
        "page_size": 10,
        "type": "ALL_CAMPAIGNS"
    }
    
    signed_url = api.get_signed_url(
        base_url=campaigns_url,
        additional_params=additional_params,
        shop=False,
    )
    
    print(f"URL: {signed_url}")
    
    response = requests.get(url=signed_url, headers=headers, timeout=30)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
    
    print("\n📝 Analysis:")
    print("If all tests return the same 'affiliate partner cipher' error,")
    print("then we need to find out how to get the correct cipher.")
    print("The cipher we have might be for category assets, not affiliate partner operations.")
    
except Exception as e:
    print(f"❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
