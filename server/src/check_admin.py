#!/usr/bin/env python
"""
Check if DailyMetric is available in Django admin.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

def check_model_import():
    """Check if DailyMetric can be imported."""
    try:
        from tiktok.models import DailyMetric
        print("✅ DailyMetric model imported successfully")
        print(f"📋 Model: {DailyMetric}")
        print(f"📋 Table name: {DailyMetric._meta.db_table}")
        return True
    except Exception as e:
        print(f"❌ Failed to import DailyMetric: {e}")
        return False

def check_admin_registration():
    """Check if DailyMetric is registered in admin."""
    try:
        from django.contrib import admin
        from tiktok.models import DailyMetric
        
        # Check if model is registered
        if DailyMetric in admin.site._registry:
            admin_class = admin.site._registry[DailyMetric]
            print("✅ DailyMetric is registered in Django admin")
            print(f"📋 Admin class: {admin_class}")
            print(f"📋 List display: {admin_class.list_display}")
            return True
        else:
            print("❌ DailyMetric is NOT registered in Django admin")
            print("📋 Registered models:")
            for model in admin.site._registry:
                print(f"  - {model._meta.app_label}.{model._meta.model_name}")
            return False
    except Exception as e:
        print(f"❌ Error checking admin registration: {e}")
        return False

def check_database_table():
    """Check if the database table exists."""
    try:
        from django.db import connection
        
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='tiktok_daily_metrics';
            """)
            result = cursor.fetchone()
            
            if result:
                print("✅ Database table 'tiktok_daily_metrics' exists")
                
                # Check table structure
                cursor.execute("PRAGMA table_info(tiktok_daily_metrics);")
                columns = cursor.fetchall()
                print("📋 Table columns:")
                for col in columns:
                    print(f"  - {col[1]} ({col[2]})")
                return True
            else:
                print("❌ Database table 'tiktok_daily_metrics' does NOT exist")
                
                # List all tiktok tables
                cursor.execute("""
                    SELECT name FROM sqlite_master 
                    WHERE type='table' AND name LIKE 'tiktok_%';
                """)
                tables = cursor.fetchall()
                print("📋 Existing TikTok tables:")
                for table in tables:
                    print(f"  - {table[0]}")
                return False
                
    except Exception as e:
        print(f"❌ Error checking database table: {e}")
        return False

def check_migration_status():
    """Check migration status."""
    try:
        from django.db.migrations.executor import MigrationExecutor
        from django.db import connection
        
        executor = MigrationExecutor(connection)
        plan = executor.migration_plan([('tiktok', '0022_add_daily_metrics_model')])
        
        if plan:
            print("❌ Migration 0022_add_daily_metrics_model is NOT applied")
            print("📋 Unapplied migrations:")
            for migration, backwards in plan:
                print(f"  - {migration}")
            return False
        else:
            print("✅ Migration 0022_add_daily_metrics_model is applied")
            return True
            
    except Exception as e:
        print(f"❌ Error checking migration status: {e}")
        return False

def main():
    """Run all checks."""
    print("🔍 Django Admin Check for DailyMetric")
    print("=" * 50)
    
    checks = [
        ("Model Import", check_model_import),
        ("Migration Status", check_migration_status),
        ("Database Table", check_database_table),
        ("Admin Registration", check_admin_registration),
    ]
    
    passed = 0
    total = len(checks)
    
    for check_name, check_func in checks:
        print(f"\n🔍 {check_name}:")
        try:
            if check_func():
                passed += 1
            print()
        except Exception as e:
            print(f"❌ {check_name} failed with exception: {e}")
    
    print("=" * 50)
    print(f"🎯 Results: {passed}/{total} checks passed")
    
    if passed == total:
        print("🎉 DailyMetric should be visible in Django admin!")
        print("📋 Go to: /admin/tiktok/dailymetric/")
    else:
        print("⚠️ Issues found. DailyMetric may not be visible in admin.")
        
        if passed < 2:  # If model import or migration failed
            print("\n🔧 Try running:")
            print("  python manage.py migrate tiktok")
        
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
