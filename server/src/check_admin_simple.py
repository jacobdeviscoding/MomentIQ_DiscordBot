#!/usr/bin/env python3
"""
Simple script to check if ShowcaseUpdate is in Django admin.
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

print("🔍 Checking Django Admin Registration")
print("=" * 40)

try:
    # Check admin registry
    from django.contrib import admin
    
    print("📊 All registered models in admin:")
    for model, admin_class in admin.site._registry.items():
        app_label = model._meta.app_label
        model_name = model._meta.model_name
        print(f"   • {app_label}.{model_name} -> {admin_class.__class__.__name__}")
    
    print(f"\n📊 Total registered models: {len(admin.site._registry)}")
    
    # Check specifically for ShowcaseUpdate
    print("\n🔍 Looking for ShowcaseUpdate...")
    from tiktok.models import ShowcaseUpdate
    
    if ShowcaseUpdate in admin.site._registry:
        print("   ✅ ShowcaseUpdate IS registered in admin")
        admin_class = admin.site._registry[ShowcaseUpdate]
        print(f"   📊 Admin class: {admin_class.__class__.__name__}")
    else:
        print("   ❌ ShowcaseUpdate is NOT registered in admin")
        
        # Check if it's importable
        print("   🧪 Testing import...")
        try:
            from tiktok.admin import ShowcaseUpdateAdmin
            print("   ✅ ShowcaseUpdateAdmin can be imported")
        except Exception as import_error:
            print(f"   ❌ ShowcaseUpdateAdmin import failed: {str(import_error)}")
    
    # Test database access
    print("\n🗄️ Testing database access...")
    try:
        count = ShowcaseUpdate.objects.count()
        print(f"   ✅ Database table exists, records: {count}")
    except Exception as db_error:
        print(f"   ❌ Database error: {str(db_error)}")
        if "does not exist" in str(db_error):
            print("   💡 Table needs to be created")
    
except Exception as e:
    print(f"❌ Error: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n✅ Check complete")
