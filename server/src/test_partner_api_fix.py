#!/usr/bin/env python3
"""
Test script to verify that the PartnerAPI fix works correctly.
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
    
    # Test the PartnerAPI import and instantiation
    print("Testing PartnerAPI import...")
    from integration.tiktok import PartnerAPI
    print("✓ SUCCESS: PartnerAPI imported successfully!")
    
    # Test instantiation
    print("Testing PartnerAPI instantiation...")
    partner_api = PartnerAPI()
    print("✓ SUCCESS: PartnerAPI instantiated successfully!")
    
    # Test that the partner_auth_info property can be accessed
    # (This will fail if no partner auth exists, but that's expected)
    print("Testing partner_auth_info property access...")
    try:
        auth_info = partner_api.partner_auth_info
        print("✓ SUCCESS: partner_auth_info accessed successfully!")
        print(f"  Shop name: {auth_info.shop_name}")
        print(f"  Shop ID: {auth_info.shop_id}")
    except ValueError as e:
        print(f"⚠️  EXPECTED: {e}")
        print("  This is expected if no partner authorization exists yet.")
    
    print("\n🎉 The PartnerAPI user attribute issue has been fixed!")
    print("The API can now be instantiated without requiring a user attribute.")
    
except ImportError as e:
    print(f"❌ IMPORT ERROR: {e}")
except Exception as e:
    print(f"❌ OTHER ERROR: {e}")
    import traceback
    traceback.print_exc()
