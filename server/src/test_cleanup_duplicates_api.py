#!/usr/bin/env python3
"""
Test script for the new Campaign Products Cleanup API.

This script tests the cleanup duplicate campaign products functionality
both in dry-run mode and actual cleanup mode.
"""

import os
import sys
import django
import requests
from datetime import datetime, timezone

# Add the server directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.models import CampaignProduct
from core.logger import logger


def test_cleanup_api():
    """Test the cleanup duplicate campaign products API."""
    
    print("🧪 Testing Campaign Products Cleanup API")
    print("=" * 60)
    
    # First, let's check current state
    print("\n1️⃣ Checking current database state...")
    
    total_products = CampaignProduct.objects.count()
    print(f"   📊 Total campaign products: {total_products}")
    
    # Find duplicates manually to verify
    from django.db.models import Count
    duplicate_product_ids = (
        CampaignProduct.objects
        .values('product_id')
        .annotate(count=Count('id'))
        .filter(count__gt=1)
        .values_list('product_id', flat=True)
    )
    
    duplicate_count = len(list(duplicate_product_ids))
    print(f"   🔍 Product IDs with duplicates: {duplicate_count}")
    
    if duplicate_count == 0:
        print("   ✅ No duplicates found - creating test data...")
        create_test_duplicates()
        duplicate_count = len(list(duplicate_product_ids))
    
    # Show some examples
    if duplicate_count > 0:
        print(f"\n   📋 Example duplicates:")
        for product_id in list(duplicate_product_ids)[:3]:
            products = CampaignProduct.objects.filter(product_id=product_id)
            print(f"      Product {product_id}: {products.count()} records")
            for p in products:
                commission = (p.calculated_commission_rate or p.total_commission_rate or 0) / 100
                print(f"        - Campaign {p.campaign_id}: {commission:.2f}% (synced: {p.last_synced_at})")
    
    # Test dry run first
    print("\n2️⃣ Testing dry run mode...")
    
    try:
        # Assuming the API is running on localhost:8000
        api_url = "http://localhost:8000/api/v1/tiktok/partner/campaigns/products/cleanup-duplicates/"
        
        # Test dry run
        response = requests.post(f"{api_url}?dry_run=true&limit=5")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Dry run successful!")
            print(f"   📊 Results: {data['data']['records_deleted']} would be deleted, {data['data']['records_kept']} would be kept")
            
            if data['data']['cleanup_summary']:
                print(f"   📋 First example:")
                example = data['data']['cleanup_summary'][0]
                print(f"      Product {example['product_id']}: {example['deleted']} deleted, {example['kept']} kept")
        else:
            print(f"   ❌ Dry run failed: {response.status_code}")
            print(f"   📄 Response: {response.text}")
            return
            
    except requests.exceptions.ConnectionError:
        print("   ⚠️ API server not running - testing service directly...")
        test_service_directly()
        return
    
    # Ask user if they want to proceed with actual cleanup
    print("\n3️⃣ Ready for actual cleanup...")
    proceed = input("   🤔 Proceed with actual cleanup? (y/N): ").lower().strip()
    
    if proceed == 'y':
        print("   🧹 Running actual cleanup...")
        
        response = requests.post(f"{api_url}?dry_run=false&limit=5")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Cleanup completed!")
            print(f"   📊 Results: {data['data']['records_deleted']} deleted, {data['data']['records_kept']} kept")
            print(f"   ⏱️ Processing time: {data['data']['processing_time']}")
        else:
            print(f"   ❌ Cleanup failed: {response.status_code}")
            print(f"   📄 Response: {response.text}")
    else:
        print("   ⏭️ Skipping actual cleanup")
    
    print("\n✅ API test completed!")


def test_service_directly():
    """Test the service directly when API server is not running."""
    
    print("   🔧 Testing CampaignProductService directly...")
    
    from tiktok.services.campaign_products import CampaignProductService
    
    service = CampaignProductService()
    
    # Test dry run
    result = service.cleanup_duplicate_products(dry_run=True, limit=5)
    
    print(f"   ✅ Service test successful!")
    print(f"   📊 Results: {result['records_deleted']} would be deleted, {result['records_kept']} would be kept")
    print(f"   🕒 Processing time: {result['processing_time']}")
    
    if result['cleanup_summary']:
        print(f"   📋 First example:")
        example = result['cleanup_summary'][0]
        print(f"      Product {example['product_id']}: {example['deleted']} deleted, {example['kept']} kept")


def create_test_duplicates():
    """Create some test duplicate records for testing."""
    
    print("   🏗️ Creating test duplicate records...")
    
    # Create test duplicates with different commission rates and sync times
    test_product_id = "TEST_DUPLICATE_123456789"
    
    # Create 3 records with same product_id but different campaigns and commission rates
    test_records = [
        {
            "product_id": test_product_id,
            "campaign_id": "CAMPAIGN_A_HIGH_COMMISSION",
            "name": "Test Product - High Commission",
            "shop_name": "Test Shop A",
            "review_status": "APPROVED",
            "is_available": True,
            "calculated_commission_rate": 2700,  # 27%
            "total_commission_rate": 2700,
            "last_synced_at": datetime.now(timezone.utc)
        },
        {
            "product_id": test_product_id,
            "campaign_id": "CAMPAIGN_B_MED_COMMISSION",
            "name": "Test Product - Medium Commission",
            "shop_name": "Test Shop B",
            "review_status": "APPROVED",
            "is_available": True,
            "calculated_commission_rate": 1900,  # 19%
            "total_commission_rate": 1900,
            "last_synced_at": datetime.now(timezone.utc)
        },
        {
            "product_id": test_product_id,
            "campaign_id": "CAMPAIGN_C_LOW_COMMISSION",
            "name": "Test Product - Low Commission (OLD)",
            "shop_name": "Test Shop C",
            "review_status": "APPROVED",
            "is_available": True,
            "calculated_commission_rate": 1500,  # 15%
            "total_commission_rate": 1500,
            "last_synced_at": datetime(2025, 11, 3, 0, 37, 0, tzinfo=timezone.utc)  # Older date
        }
    ]
    
    for record_data in test_records:
        CampaignProduct.objects.create(**record_data)
    
    print(f"   ✅ Created {len(test_records)} test duplicate records for product {test_product_id}")


if __name__ == "__main__":
    test_cleanup_api()
