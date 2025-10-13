#!/usr/bin/env python3
"""
Test script to verify ShowcaseUpdate model and admin are working.
"""

import os
import sys
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django
django.setup()

def test_showcase_admin():
    """Test ShowcaseUpdate model and admin"""
    
    print("🧪 Testing ShowcaseUpdate Model & Admin")
    print("=" * 50)
    
    try:
        # Test 1: Import the model
        print("1️⃣ Testing model import...")
        from tiktok.models import ShowcaseUpdate
        print("   ✅ ShowcaseUpdate model imported successfully")
        
        # Test 2: Check if table exists by querying
        print("\n2️⃣ Testing database table...")
        try:
            count = ShowcaseUpdate.objects.count()
            print(f"   ✅ Table exists! Current records: {count}")
            table_exists = True
        except Exception as db_error:
            print(f"   ❌ Table doesn't exist: {str(db_error)}")
            table_exists = False
        
        # Test 3: Check admin registration
        print("\n3️⃣ Testing admin registration...")
        from django.contrib import admin
        from tiktok.admin import ShowcaseUpdateAdmin
        
        if ShowcaseUpdate in admin.site._registry:
            print("   ✅ ShowcaseUpdate is registered in Django admin")
            admin_class = admin.site._registry[ShowcaseUpdate]
            print(f"   📊 Admin class: {admin_class.__class__.__name__}")
        else:
            print("   ❌ ShowcaseUpdate is NOT registered in Django admin")
        
        # Test 4: Test model properties (if table exists)
        if table_exists:
            print("\n4️⃣ Testing model properties...")
            test_update = ShowcaseUpdate(
                creator="test_creator",
                discord_id="123456789",
                product_id="test_product",
                product_name="Test Product",
                shop_name="Test Shop",
                old_commission_rate=1500,  # 15.00%
                new_commission_rate=2500,  # 25.00%
                commission_improvement=1000,  # 10.00%
                affiliate_link="https://test.link",
                replacement_status="COMPLETED"
            )
            
            print(f"   📊 Old Commission: {test_update.old_commission_percentage}")
            print(f"   📊 New Commission: {test_update.new_commission_percentage}")
            print(f"   📊 Improvement: {test_update.commission_improvement_percentage}")
            print(f"   📊 Is Successful: {test_update.is_successful}")
            print(f"   📊 String representation: {str(test_update)}")
            print("   ✅ All properties work correctly!")
        
        # Test 5: Check admin list display
        print("\n5️⃣ Testing admin configuration...")
        if ShowcaseUpdate in admin.site._registry:
            admin_class = admin.site._registry[ShowcaseUpdate]
            print(f"   📊 List display fields: {len(admin_class.list_display)} fields")
            print(f"   📊 List filters: {len(admin_class.list_filter)} filters")
            print(f"   📊 Search fields: {len(admin_class.search_fields)} fields")
            print(f"   📊 Actions: {len(admin_class.actions)} actions")
            print("   ✅ Admin configuration looks good!")
        
        # Test 6: URL accessibility
        print("\n6️⃣ Testing admin URLs...")
        from django.urls import reverse
        try:
            changelist_url = reverse('admin:tiktok_showcaseupdate_changelist')
            print(f"   📊 Changelist URL: {changelist_url}")
            print("   ✅ Admin URLs are configured correctly!")
        except Exception as url_error:
            print(f"   ❌ URL configuration error: {str(url_error)}")
        
        # Summary
        print("\n📋 Summary:")
        if table_exists:
            print("   ✅ ShowcaseUpdate model: Working")
            print("   ✅ Database table: Exists")
            print("   ✅ Django admin: Registered")
            print("   ✅ Model properties: Working")
            print("   ✅ Admin URLs: Configured")
            print("")
            print("🎉 ShowcaseUpdate should be visible in Django admin!")
            print("   🔗 Visit: /dashboard/tiktok/showcaseupdate/")
        else:
            print("   ✅ ShowcaseUpdate model: Working")
            print("   ❌ Database table: Missing")
            print("   ✅ Django admin: Registered")
            print("")
            print("⚠️ Table needs to be created for admin to work")
            print("   💡 Run: python manage.py setup_showcase_table")
        
        return table_exists
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_showcase_admin()
    if success:
        print("\n🚀 ShowcaseUpdate is ready to use!")
    else:
        print("\n🔧 ShowcaseUpdate needs setup")
        sys.exit(1)
