#!/usr/bin/env python3
"""
Test script to verify that the PartnerInfo null discord_id fix works correctly.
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
    
    # Test the PartnerInfo model with null discord_id
    print("Testing PartnerInfo model with null discord_id...")
    from tiktok.models import PartnerInfo, CategoryAsset
    from tiktok.services.partner import PartnerService
    
    # Clean up any existing test data
    PartnerInfo.objects.filter(discord_id=None).delete()
    print("Cleaned up existing test data")
    
    # Test creating PartnerInfo with null discord_id
    print("Testing PartnerInfo creation with null discord_id...")
    partner_info = PartnerInfo.objects.create(discord_id=None)
    print(f"✓ SUCCESS: Created PartnerInfo with null discord_id: {partner_info}")
    
    # Test the PartnerService.save_category_assets method
    print("Testing PartnerService.save_category_assets...")
    partner_service = PartnerService()
    
    # Mock category assets data
    mock_category_assets = [
        {
            "cipher": "test_cipher_1",
            "target_market": "US",
            "category": {
                "id": "cat_123",
                "name": "Test Category 1"
            }
        },
        {
            "cipher": "test_cipher_2", 
            "target_market": "UK",
            "category": {
                "id": "cat_456",
                "name": "Test Category 2"
            }
        }
    ]
    
    try:
        saved_assets = partner_service.save_category_assets(None, mock_category_assets)
        print(f"✓ SUCCESS: Saved {len(saved_assets)} category assets")
        
        for asset in saved_assets:
            print(f"  - {asset.category_name} ({asset.cipher})")
            
    except Exception as e:
        print(f"❌ ERROR saving category assets: {e}")
        raise
    
    # Test retrieving category assets
    print("Testing PartnerService.get_category_assets...")
    try:
        retrieved_assets = partner_service.get_category_assets(None)
        print(f"✓ SUCCESS: Retrieved {len(retrieved_assets)} category assets")
        
        for asset in retrieved_assets:
            print(f"  - {asset.category_name} ({asset.cipher})")
            
    except Exception as e:
        print(f"❌ ERROR retrieving category assets: {e}")
        raise
    
    # Test getting category ciphers
    print("Testing PartnerService.get_category_ciphers...")
    try:
        ciphers = partner_service.get_category_ciphers(None)
        print(f"✓ SUCCESS: Retrieved {len(ciphers)} category ciphers: {ciphers}")
        
    except Exception as e:
        print(f"❌ ERROR retrieving category ciphers: {e}")
        raise
    
    print("\n🎉 The PartnerInfo null discord_id issue has been fixed!")
    print("Partner category assets can now be saved and retrieved successfully.")
    
    # Clean up test data
    print("\nCleaning up test data...")
    PartnerInfo.objects.filter(discord_id=None).delete()
    print("✓ Test data cleaned up")
    
except Exception as e:
    print(f"❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
