#!/usr/bin/env python3
"""
Direct SQL script to add the missing showcase tracking columns to the AffiliateLink table.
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

from django.db import connection, transaction

def add_showcase_columns():
    """Add the missing showcase tracking columns directly via SQL"""
    
    print("🔧 Adding showcase tracking columns to tiktok_affiliate_links table")
    print("=" * 70)
    
    try:
        with connection.cursor() as cursor:
            # Check if columns already exist
            print("📊 Checking existing columns...")
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'tiktok_affiliate_links' 
                AND column_name IN ('used_in_showcase', 'showcase_updated_at')
            """)
            existing_columns = [row[0] for row in cursor.fetchall()]
            
            print(f"   Existing showcase columns: {existing_columns}")
            
            # Add used_in_showcase column if it doesn't exist
            if 'used_in_showcase' not in existing_columns:
                print("➕ Adding used_in_showcase column...")
                cursor.execute("""
                    ALTER TABLE tiktok_affiliate_links 
                    ADD COLUMN used_in_showcase BOOLEAN NOT NULL DEFAULT FALSE
                """)
                print("   ✅ used_in_showcase column added")
            else:
                print("   ✅ used_in_showcase column already exists")
            
            # Add showcase_updated_at column if it doesn't exist
            if 'showcase_updated_at' not in existing_columns:
                print("➕ Adding showcase_updated_at column...")
                cursor.execute("""
                    ALTER TABLE tiktok_affiliate_links 
                    ADD COLUMN showcase_updated_at TIMESTAMP NULL
                """)
                print("   ✅ showcase_updated_at column added")
            else:
                print("   ✅ showcase_updated_at column already exists")
            
            # Verify the columns were added
            print("\n📊 Verifying columns...")
            cursor.execute("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = 'tiktok_affiliate_links' 
                AND column_name IN ('used_in_showcase', 'showcase_updated_at')
                ORDER BY column_name
            """)
            
            columns = cursor.fetchall()
            
            if len(columns) >= 2:
                print("   ✅ Both columns verified:")
                for col in columns:
                    print(f"      • {col[0]}: {col[1]} (nullable: {col[2]}, default: {col[3]})")
                return True
            else:
                print(f"   ❌ Only {len(columns)} columns found, expected 2")
                return False
                
    except Exception as e:
        print(f"❌ Failed to add columns: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_django_model():
    """Test that Django can use the new columns"""
    
    print("\n🧪 Testing Django model with new columns...")
    
    try:
        from tiktok.models import AffiliateLink
        from django.utils import timezone
        
        # Test that we can query the new fields
        total_links = AffiliateLink.objects.count()
        showcase_links = AffiliateLink.objects.filter(used_in_showcase=True).count()
        
        print(f"   📊 Total affiliate links: {total_links}")
        print(f"   📊 Links used in showcase: {showcase_links}")
        
        # Test that we can update the fields (if there are any links)
        if total_links > 0:
            test_link = AffiliateLink.objects.first()
            original_showcase_status = test_link.used_in_showcase
            
            # Toggle the showcase status
            test_link.used_in_showcase = not original_showcase_status
            test_link.showcase_updated_at = timezone.now()
            test_link.save()
            
            # Verify the change
            test_link.refresh_from_db()
            if test_link.used_in_showcase != original_showcase_status:
                print("   ✅ Successfully updated showcase tracking fields")
                
                # Restore original value
                test_link.used_in_showcase = original_showcase_status
                test_link.save()
            else:
                print("   ❌ Failed to update showcase tracking fields")
                return False
        
        print("   ✅ Django model test successful!")
        return True
        
    except Exception as e:
        print(f"   ❌ Django model test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def update_migration_history():
    """Update Django's migration history to reflect the changes"""
    
    print("\n📝 Updating Django migration history...")
    
    try:
        with connection.cursor() as cursor:
            # Check if the migration is already recorded
            cursor.execute("""
                SELECT id FROM django_migrations 
                WHERE app = 'tiktok' AND name = '0017_add_showcase_tracking_to_affiliate_links'
            """)
            
            if cursor.fetchone():
                print("   ✅ Migration already recorded in django_migrations")
                return True
            
            # Add the migration to the history
            cursor.execute("""
                INSERT INTO django_migrations (app, name, applied) 
                VALUES ('tiktok', '0017_add_showcase_tracking_to_affiliate_links', NOW())
            """)
            
            print("   ✅ Migration recorded in django_migrations table")
            return True
            
    except Exception as e:
        print(f"   ❌ Failed to update migration history: {str(e)}")
        return False

if __name__ == "__main__":
    try:
        print("🚀 Starting showcase columns fix...")
        
        # Step 1: Add the columns
        columns_added = add_showcase_columns()
        
        if not columns_added:
            print("❌ Failed to add columns")
            sys.exit(1)
        
        # Step 2: Test Django model
        model_works = test_django_model()
        
        if not model_works:
            print("❌ Django model test failed")
            sys.exit(1)
        
        # Step 3: Update migration history
        migration_updated = update_migration_history()
        
        if migration_updated:
            print("\n🎉 SUCCESS! Showcase tracking columns added successfully!")
        else:
            print("\n⚠️ Columns added but migration history update failed")
        
        print("\n📋 Next Steps:")
        print("1. Test the Django admin: http://api.bemomentiq.com/dashboard/tiktok/affiliatelink/")
        print("2. Test the automatic workflow: python test_automatic_workflow.py")
        print("3. The ProgrammingError should be resolved!")
        
    except Exception as e:
        print(f"❌ Script failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
