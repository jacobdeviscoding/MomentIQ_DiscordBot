#!/usr/bin/env python3
"""
Emergency fix script to add the calculated_commission_rate column.
This script uses Django's database configuration to run the SQL fix.
"""

import os
import sys
import django
from django.db import connection
from django.conf import settings

# Setup Django
sys.path.append('/app')  # Add the app directory to Python path
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.prod')

try:
    django.setup()
    print("✅ Django setup successful")
except Exception as e:
    print(f"❌ Django setup failed: {e}")
    sys.exit(1)


def run_sql_file(sql_file_path):
    """Run SQL commands from a file using Django's database connection."""
    try:
        with open(sql_file_path, 'r') as file:
            sql_content = file.read()

        with connection.cursor() as cursor:
            # Execute the SQL
            cursor.execute(sql_content)

            # Fetch any results
            try:
                results = cursor.fetchall()
                if results:
                    print("\n📊 SQL Results:")
                    for row in results:
                        print(f"   {row}")
            except Exception:
                # No results to fetch (normal for DDL statements)
                pass

        return True

    except Exception as e:
        print(f"❌ SQL execution failed: {e}")
        return False


def main():
    """Main function to run the emergency fix."""
    print("🚨 EMERGENCY FIX: Adding calculated_commission_rate column")
    print("=" * 60)

    try:
        # Run the emergency fix SQL
        sql_file = 'emergency_fix_commission_column.sql'

        if not os.path.exists(sql_file):
            print(f"❌ SQL file not found: {sql_file}")
            print("   Make sure you're running this from the server/src directory")
            return False

        print(f"🔄 Running SQL fix from {sql_file}...")

        if run_sql_file(sql_file):
            print("\n✅ EMERGENCY FIX COMPLETED SUCCESSFULLY!")
            print("\n📋 What was done:")
            print("   ✅ Added calculated_commission_rate column")
            print("   ✅ Populated existing records with calculated rates")
            print("   ✅ Created database index for performance")
            print("   ✅ Marked Django migration as applied")
            print("\n🎯 Next steps:")
            print("   1. Check the dashboard - it should work now!")
            print("   2. Test campaign products sync")
            print("   3. Verify commission rate calculations")
            return True
        else:
            print("\n❌ EMERGENCY FIX FAILED!")
            return False

    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
