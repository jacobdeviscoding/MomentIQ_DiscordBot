#!/usr/bin/env python3
"""
Quick script to apply the token field size fix.
"""

import os
import sys
import django
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

try:
    django.setup()
    print("✅ Django setup successful")
    
    # Apply migration using Django's migration system
    from django.core.management import call_command
    
    print("🔧 Applying migration to increase token fields to 2000 characters...")
    
    try:
        call_command('migrate', 'tiktok', '0012_increase_partner_token_field_sizes_to_2000', verbosity=2)
        print("✅ Migration applied successfully!")
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        print("🔄 Trying to apply all pending migrations...")
        try:
            call_command('migrate', 'tiktok', verbosity=2)
            print("✅ All migrations applied!")
        except Exception as e2:
            print(f"❌ All migrations failed: {e2}")
            
    # Test the field sizes
    print("\n🧪 Testing field sizes...")
    from tiktok.models import PartnerAuthInfo
    
    access_token_field = PartnerAuthInfo._meta.get_field('access_token')
    refresh_token_field = PartnerAuthInfo._meta.get_field('refresh_token')
    
    print(f"📊 access_token max_length: {access_token_field.max_length}")
    print(f"📊 refresh_token max_length: {refresh_token_field.max_length}")
    
    if access_token_field.max_length >= 2000:
        print("✅ Token fields are now large enough for TikTok partner tokens!")
    else:
        print("❌ Token fields are still too small")
        
except Exception as setup_error:
    print(f"❌ Setup failed: {setup_error}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("🎯 Token Length Analysis:")
print("- Previous token: 386 characters (failed at 255 limit)")
print("- Current token: 518 characters (failed at 500 limit)")  
print("- New field size: 2000 characters (should handle future growth)")
print("="*60)
