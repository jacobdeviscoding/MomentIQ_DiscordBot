#!/usr/bin/env python3
"""
Script to apply the showcase tracking migration to the AffiliateLink model.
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

from django.core.management import execute_from_command_line
from django.db import connection

def apply_migration():
    """Apply the showcase tracking migration"""
    
    print("🔧 Applying showcase tracking migration to AffiliateLink model")
    print("=" * 60)
    
    try:
        # Check if the columns already exist
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'tiktok_affiliate_links' 
                AND column_name IN ('used_in_showcase', 'showcase_updated_at')
            """)
            existing_columns = [row[0] for row in cursor.fetchall()]
            
            print(f"📊 Existing showcase columns: {existing_columns}")
            
            if 'used_in_showcase' in existing_columns and 'showcase_updated_at' in existing_columns:
                print("✅ Showcase tracking columns already exist!")
                return True
        
        # Apply the migration
        print("🔄 Applying migration 0017_add_showcase_tracking_to_affiliate_links...")
        
        execute_from_command_line([
            'manage.py', 
            'migrate', 
            'tiktok', 
            '0017_add_showcase_tracking_to_affiliate_links',
            '--verbosity=2'
        ])
        
        print("✅ Migration applied successfully!")
        
        # Verify the columns were added
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = 'tiktok_affiliate_links' 
                AND column_name IN ('used_in_showcase', 'showcase_updated_at')
                ORDER BY column_name
            """)
            
            columns = cursor.fetchall()
            
            if columns:
                print("\n📊 Added columns:")
                for col in columns:
                    print(f"   • {col[0]}: {col[1]} (nullable: {col[2]}, default: {col[3]})")
            else:
                print("❌ Columns were not added successfully")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {str(e)}")
        
        # Try to run all pending migrations
        print("\n🔄 Trying to run all pending tiktok migrations...")
        try:
            execute_from_command_line(['manage.py', 'migrate', 'tiktok', '--verbosity=2'])
            print("✅ All migrations applied successfully!")
            return True
        except Exception as e2:
            print(f"❌ All migrations failed: {str(e2)}")
            return False

def test_model():
    """Test that the model works with the new fields"""
    
    print("\n🧪 Testing AffiliateLink model with new fields...")
    
    try:
        from tiktok.models import AffiliateLink
        
        # Check the field definitions
        used_in_showcase_field = AffiliateLink._meta.get_field('used_in_showcase')
        showcase_updated_at_field = AffiliateLink._meta.get_field('showcase_updated_at')
        
        print(f"✅ used_in_showcase field: {used_in_showcase_field.__class__.__name__}")
        print(f"✅ showcase_updated_at field: {showcase_updated_at_field.__class__.__name__}")
        
        # Test querying
        count = AffiliateLink.objects.count()
        print(f"📊 Total affiliate links: {count}")
        
        # Test filtering by new fields
        showcase_links = AffiliateLink.objects.filter(used_in_showcase=True).count()
        print(f"📊 Links used in showcase: {showcase_links}")
        
        print("✅ Model test successful!")
        return True
        
    except Exception as e:
        print(f"❌ Model test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    try:
        success = apply_migration()
        
        if success:
            test_success = test_model()
            
            if test_success:
                print("\n🎉 Migration and testing completed successfully!")
                print("\n📋 Next steps:")
                print("1. The AffiliateLink model now has showcase tracking fields")
                print("2. The automatic workflow should work without database errors")
                print("3. Test the workflow: python test_automatic_workflow.py")
                print("4. Check Django admin: /dashboard/tiktok/affiliatelink/")
            else:
                print("\n⚠️ Migration applied but model testing failed")
        else:
            print("\n❌ Migration failed")
            sys.exit(1)
        
    except Exception as e:
        print(f"❌ Script failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
