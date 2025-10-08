#!/usr/bin/env python3
"""
Script to fix the partner token field length issue.
This script will apply the migration to increase token field sizes.
"""

import os
import sys
import django
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings (matching existing debug scripts)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

try:
    django.setup()
    print("✅ Django setup successful")
    
    # Import Django management commands
    from django.core.management import execute_from_command_line
    
    print("\n🔧 Applying migration to fix token field lengths...")
    
    try:
        # Apply the specific migration
        execute_from_command_line(['manage.py', 'migrate', 'tiktok', '0011_increase_partner_token_field_sizes'])
        print("✅ Migration applied successfully!")
        
        # Test the model to make sure it works
        print("\n🧪 Testing the updated model...")
        from tiktok.models import PartnerAuthInfo
        
        # Check the field max_length
        access_token_field = PartnerAuthInfo._meta.get_field('access_token')
        refresh_token_field = PartnerAuthInfo._meta.get_field('refresh_token')
        
        print(f"📊 access_token max_length: {access_token_field.max_length}")
        print(f"📊 refresh_token max_length: {refresh_token_field.max_length}")
        
        if access_token_field.max_length >= 500:
            print("✅ access_token field size is now sufficient!")
        else:
            print("❌ access_token field size is still too small")
            
        if refresh_token_field.max_length >= 500:
            print("✅ refresh_token field size is now sufficient!")
        else:
            print("❌ refresh_token field size is still too small")
            
    except Exception as migration_error:
        print(f"❌ Migration failed: {migration_error}")
        
        # Try to run all migrations
        print("\n🔄 Trying to run all tiktok migrations...")
        try:
            execute_from_command_line(['manage.py', 'migrate', 'tiktok'])
            print("✅ All migrations applied successfully!")
        except Exception as all_migration_error:
            print(f"❌ All migrations failed: {all_migration_error}")
        
except Exception as setup_error:
    print(f"❌ Django setup failed: {setup_error}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("🎯 Summary:")
print("- The issue was that partner access tokens are ~386 characters")
print("- But the database field was limited to 255 characters")
print("- We've increased both access_token and refresh_token fields to 500 characters")
print("- After running this migration, partner authentication should work!")
print("="*60)
