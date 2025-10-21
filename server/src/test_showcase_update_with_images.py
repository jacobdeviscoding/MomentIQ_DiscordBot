#!/usr/bin/env python3
"""
Test script to verify ShowcaseUpdate model with main image functionality.
"""

import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
django.setup()

from tiktok.models import ShowcaseUpdate, ShowcaseProduct, TTCreator
from core.models import User
from datetime import datetime
from django.utils import timezone


def test_showcase_update_with_main_image():
    """Test creating ShowcaseUpdate with main image from ShowcaseProduct."""
    
    print("🧪 Testing ShowcaseUpdate with main image functionality...")
    print("=" * 60)
    
    # Test data
    test_discord_id = "712070762927751178"
    test_product_id = "1731603196057654264"
    test_main_image = "https://p16-oec-general-useast5.ttcdn-us.com/tos-useast5-i-omjb5zjo8w-tx/cfdf8241e5f74986b5675e916a2e0328~tplv-fhlh96nyum-resize-jpeg:800:800.jpeg"
    
    try:
        # Step 1: Check if we have a ShowcaseProduct with main image
        print("1️⃣ Checking for existing ShowcaseProduct...")
        
        showcase_product = ShowcaseProduct.objects.filter(
            discord_id=test_discord_id,
            product_id=test_product_id
        ).first()
        
        if showcase_product:
            print(f"✅ Found ShowcaseProduct: {showcase_product.product_id}")
            print(f"   Main image: {showcase_product.main_image[:50]}..." if showcase_product.main_image else "   No main image")
        else:
            print("⚠️ No existing ShowcaseProduct found, creating test data...")
            
            # Create test user and creator if needed
            user, created = User.objects.get_or_create(
                discord_id=test_discord_id,
                defaults={'username': 'test_user'}
            )
            
            creator, created = TTCreator.objects.get_or_create(
                discord_id=user,
                defaults={'username': 'test_creator'}
            )
            
            # Create test ShowcaseProduct with main image
            showcase_product = ShowcaseProduct.objects.create(
                creator=creator,
                discord_id=test_discord_id,
                product_id=test_product_id,
                commission_rate=1500,
                collaboration_id="7563568379240498958",
                main_image=test_main_image,
                sync_run_id="test_run"
            )
            print(f"✅ Created test ShowcaseProduct: {showcase_product.product_id}")
        
        # Step 2: Test the fetch_and_update_main_image method
        print("\n2️⃣ Testing fetch_and_update_main_image method...")
        
        # Create a test ShowcaseUpdate without main image
        test_update = ShowcaseUpdate(
            creator="test_creator",
            discord_id=test_discord_id,
            product_id=test_product_id,
            product_name="Test Product Name",
            shop_name="Test Shop",
            old_commission_rate=1500,
            new_commission_rate=2500,
            commission_improvement=1000,
            affiliate_link="https://affiliate-us.tiktok.com/api/v1/share/test123",
            link_id="test_link_123",
            replacement_status="COMPLETED",
            replacement_method="AUTOMATIC",
            remove_api_success=True,
            add_api_success=True,
            replacement_started_at=timezone.now(),
            replacement_completed_at=timezone.now()
        )
        
        print(f"📝 Created test ShowcaseUpdate (not saved yet)")
        print(f"   Main image before: '{test_update.main_image}'")
        
        # Test the fetch method
        result = test_update.fetch_and_update_main_image()
        print(f"   fetch_and_update_main_image() returned: {result}")
        print(f"   Main image after: '{test_update.main_image[:50]}...'" if test_update.main_image else "   Main image after: (empty)")
        
        # Step 3: Test has_main_image property
        print(f"\n3️⃣ Testing has_main_image property: {test_update.has_main_image}")
        
        # Step 4: Show the fields that will be available in Discord notifications
        print("\n4️⃣ Fields available for Discord notifications:")
        print(f"   📦 Product ID: {test_update.product_id}")
        print(f"   🔗 Affiliate Link: {test_update.affiliate_link[:50]}...")
        print(f"   🖼️ Main Image: {test_update.main_image[:50]}..." if test_update.main_image else "   🖼️ Main Image: (none)")
        print(f"   👤 Creator: {test_update.creator}")
        print(f"   🏪 Shop: {test_update.shop_name}")
        print(f"   📊 Commission: {test_update.old_commission_rate/100:.2f}% → {test_update.new_commission_rate/100:.2f}%")
        
        # Step 5: Test Discord embed structure
        print("\n5️⃣ Discord embed preview:")
        print("   Title: 🎉 Showcase Product Updated!")
        print(f"   Description: **{test_update.product_name}** • {test_update.shop_name}")
        print(f"                📊 **{test_update.old_commission_rate/100:.2f}%** → **{test_update.new_commission_rate/100:.2f}%** (+{test_update.commission_improvement/100:.2f}%)")
        print("   Fields:")
        print(f"     👤 Creator: {test_update.creator}")
        print(f"     🔗 Product ID: `{test_update.product_id}`")
        print(f"     🕐 Updated: <timestamp>")
        print(f"     🔗 Affiliate Link: `{test_update.affiliate_link[:50]}...`")
        if test_update.main_image:
            print(f"   Image: {test_update.main_image}")
        else:
            print("   Image: (none)")
        
        print("\n✅ All tests completed successfully!")
        
        return {
            'showcase_product_exists': bool(showcase_product),
            'main_image_fetched': result,
            'has_main_image': test_update.has_main_image,
            'product_id': test_update.product_id,
            'affiliate_link_length': len(test_update.affiliate_link),
            'main_image_length': len(test_update.main_image) if test_update.main_image else 0
        }
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    result = test_showcase_update_with_images()
    
    if result:
        print("\n📋 Test Results Summary:")
        for key, value in result.items():
            print(f"  {key}: {value}")
        
        print("\n💡 Next steps:")
        print("1. Run migrations: python manage.py migrate tiktok")
        print("2. Test the actual showcase replacement workflow")
        print("3. Send a test Discord notification to see the image")
    else:
        print("\n❌ Tests failed - check the error messages above")
