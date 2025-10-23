#!/usr/bin/env python3
"""
Test script to check main_image field migration status and apply if needed.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.core.management import execute_from_command_line
from django.db import connection
from tiktok.models import ShowcaseUpdate, ShowcaseProduct


def check_database_column():
    """Check if main_image column exists in database"""
    print("🔍 Checking database column...")
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'tiktok_showcase_updates' 
                AND column_name = 'main_image'
            """)
            result = cursor.fetchall()
            if result:
                print("✅ main_image column exists in database")
                return True
            else:
                print("❌ main_image column does NOT exist in database")
                return False
    except Exception as e:
        print(f"❌ Error checking database: {e}")
        return False


def check_model_field():
    """Check if main_image field exists in Django model"""
    print("🔍 Checking Django model field...")
    try:
        fields = [field.name for field in ShowcaseUpdate._meta.fields]
        if 'main_image' in fields:
            print("✅ main_image field exists in Django model")
            return True
        else:
            print("❌ main_image field missing from Django model")
            return False
    except Exception as e:
        print(f"❌ Error checking model: {e}")
        return False


def run_migration():
    """Run the migration to add main_image field"""
    print("🔄 Running migration...")
    try:
        execute_from_command_line(['manage.py', 'migrate', 'tiktok', '--verbosity=2'])
        print("✅ Migration completed successfully")
        return True
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return False


def test_admin_access():
    """Test if admin can access the field"""
    print("🔍 Testing admin configuration...")
    try:
        from django.contrib.admin.sites import site
        from tiktok.admin import ShowcaseUpdateAdmin
        
        if ShowcaseUpdate in site._registry:
            admin_class = site._registry[ShowcaseUpdate]
            print("✅ ShowcaseUpdate is registered in admin")
            
            # Check if main_image is in fieldsets
            fieldsets = admin_class.fieldsets
            main_image_found = False
            for fieldset_name, fieldset_options in fieldsets:
                if 'main_image' in fieldset_options.get('fields', []):
                    main_image_found = True
                    print(f"✅ main_image found in fieldset: {fieldset_name}")
                    break
            
            if not main_image_found:
                print("❌ main_image not found in any fieldset")
                return False
            
            # Check readonly fields
            readonly_fields = admin_class.readonly_fields
            if 'main_image_link' in readonly_fields:
                print("✅ main_image_link found in readonly_fields")
            else:
                print("❌ main_image_link not in readonly_fields")
            
            return True
        else:
            print("❌ ShowcaseUpdate not registered in admin")
            return False
    except Exception as e:
        print(f"❌ Error checking admin: {e}")
        return False


def main():
    """Main test function"""
    print("🧪 Testing main_image field migration and admin configuration...")
    print("=" * 60)
    
    # Check model field
    model_ok = check_model_field()
    
    # Check database column
    db_ok = check_database_column()
    
    # If database column is missing, run migration
    if model_ok and not db_ok:
        print("\n🔄 Model has field but database doesn't - running migration...")
        migration_ok = run_migration()
        if migration_ok:
            db_ok = check_database_column()  # Re-check after migration
    
    # Test admin configuration
    admin_ok = test_admin_access()
    
    # Summary
    print("\n📋 Summary:")
    print(f"   Django Model: {'✅' if model_ok else '❌'}")
    print(f"   Database Column: {'✅' if db_ok else '❌'}")
    print(f"   Admin Config: {'✅' if admin_ok else '❌'}")
    
    if model_ok and db_ok and admin_ok:
        print("\n🎉 Everything looks good! main_image should be visible in Django admin.")
        print("   🔗 Visit: /dashboard/tiktok/showcaseupdate/")
    else:
        print("\n⚠️ Issues found that need to be resolved.")
        
        if not model_ok:
            print("   💡 Check the ShowcaseUpdate model definition")
        if not db_ok:
            print("   💡 Run: python manage.py migrate tiktok")
        if not admin_ok:
            print("   💡 Check the ShowcaseUpdateAdmin configuration")
    
    return model_ok and db_ok and admin_ok


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
