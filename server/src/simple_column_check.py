#!/usr/bin/env python3
"""
Simple script to check if the showcase columns exist and add them if needed.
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

from django.db import connection

def main():
    try:
        with connection.cursor() as cursor:
            # Check current table structure
            cursor.execute("DESCRIBE tiktok_affiliate_links")
            columns = cursor.fetchall()
            
            column_names = [col[0] for col in columns]
            
            print("Current columns in tiktok_affiliate_links:")
            for col in column_names:
                print(f"  - {col}")
            
            # Check if our columns exist
            has_used_in_showcase = 'used_in_showcase' in column_names
            has_showcase_updated_at = 'showcase_updated_at' in column_names
            
            print(f"\nShowcase columns status:")
            print(f"  used_in_showcase: {'EXISTS' if has_used_in_showcase else 'MISSING'}")
            print(f"  showcase_updated_at: {'EXISTS' if has_showcase_updated_at else 'MISSING'}")
            
            # Add missing columns
            if not has_used_in_showcase:
                print("\nAdding used_in_showcase column...")
                cursor.execute("""
                    ALTER TABLE tiktok_affiliate_links 
                    ADD COLUMN used_in_showcase BOOLEAN NOT NULL DEFAULT FALSE
                """)
                print("  ✅ used_in_showcase added")
            
            if not has_showcase_updated_at:
                print("\nAdding showcase_updated_at column...")
                cursor.execute("""
                    ALTER TABLE tiktok_affiliate_links 
                    ADD COLUMN showcase_updated_at TIMESTAMP NULL
                """)
                print("  ✅ showcase_updated_at added")
            
            if has_used_in_showcase and has_showcase_updated_at:
                print("\n✅ All showcase columns already exist!")
            else:
                print("\n✅ Missing columns have been added!")
            
            # Test Django model
            print("\nTesting Django model...")
            from tiktok.models import AffiliateLink
            
            count = AffiliateLink.objects.count()
            print(f"  Total affiliate links: {count}")
            
            showcase_count = AffiliateLink.objects.filter(used_in_showcase=True).count()
            print(f"  Links used in showcase: {showcase_count}")
            
            print("\n🎉 SUCCESS! The database columns are now ready.")
            print("The Django admin should work without ProgrammingError.")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
