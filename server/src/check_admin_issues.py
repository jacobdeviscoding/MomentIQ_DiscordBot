#!/usr/bin/env python3
"""
Simple script to check admin configuration issues.
"""

import os
import sys
import django

# Add the current directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# Setup Django
try:
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
    django.setup()
except Exception as e:
    print(f"❌ Django setup failed: {e}")
    print("💡 Make sure you're running this from the server/src directory")
    print("💡 Or try: python manage.py shell -c \"exec(open('check_admin_issues.py').read())\"")
    sys.exit(1)

from django.contrib.admin.sites import site
from tiktok.models import AffiliateLink, ShowcaseUpdate

print("🔍 Checking Admin Configuration Issues...")
print("=" * 60)

# Check AffiliateLink admin
print("1️⃣ AffiliateLink Admin:")
if AffiliateLink in site._registry:
    admin_class = site._registry[AffiliateLink]
    
    # Get all fields from fieldsets
    all_fields = []
    for fieldset_name, fieldset_options in admin_class.fieldsets:
        fields = fieldset_options.get('fields', [])
        all_fields.extend(fields)
        if 'affiliate_link' in fields:
            print(f"   ✅ affiliate_link found in '{fieldset_name}' fieldset")
    
    if 'affiliate_link' not in all_fields:
        print("   ❌ affiliate_link NOT found in any fieldset")
    
    # Check readonly fields
    readonly_fields = admin_class.readonly_fields
    if 'affiliate_link' in readonly_fields:
        print("   ⚠️ affiliate_link is in readonly_fields (not editable)")
    else:
        print("   ✅ affiliate_link is editable (not in readonly_fields)")
else:
    print("   ❌ AffiliateLink not registered in admin")

print()

# Check ShowcaseUpdate admin
print("2️⃣ ShowcaseUpdate Admin:")
if ShowcaseUpdate in site._registry:
    admin_class = site._registry[ShowcaseUpdate]
    
    # Get all fields from fieldsets
    all_fields = []
    for fieldset_name, fieldset_options in admin_class.fieldsets:
        fields = fieldset_options.get('fields', [])
        all_fields.extend(fields)
        if 'main_image' in fields:
            print(f"   ✅ main_image found in '{fieldset_name}' fieldset")
        if 'main_image_link' in fields:
            print(f"   ✅ main_image_link found in '{fieldset_name}' fieldset")
    
    if 'main_image' not in all_fields:
        print("   ❌ main_image NOT found in any fieldset")
    if 'main_image_link' not in all_fields:
        print("   ❌ main_image_link NOT found in any fieldset")
else:
    print("   ❌ ShowcaseUpdate not registered in admin")

print()

# Check Discord environment
print("3️⃣ Discord Environment:")
discord_token = os.getenv('DISCORD_TOKEN')
channel_id = os.getenv('CHANNEL_ID')

if discord_token:
    print(f"   ✅ DISCORD_TOKEN: Set (length: {len(discord_token)} chars)")
else:
    print("   ❌ DISCORD_TOKEN: Not set")

if channel_id:
    print(f"   ✅ CHANNEL_ID: {channel_id}")
else:
    print("   ❌ CHANNEL_ID: Not set")

print()

# Test Discord connection if environment is set
if discord_token and channel_id:
    print("4️⃣ Discord Connection Test:")
    try:
        from services.discord_notifications import DiscordNotificationService
        service = DiscordNotificationService()
        connection_ok = service.test_connection()
        
        if connection_ok:
            print("   ✅ Discord connection successful")
        else:
            print("   ❌ Discord connection failed")
    except Exception as e:
        print(f"   ❌ Discord connection error: {e}")
else:
    print("4️⃣ Discord Connection Test: Skipped (environment not set)")

print()
print("📋 Summary:")
print("   - If affiliate_link field is in fieldsets but you can't see it, try:")
print("     1. Refresh your browser")
print("     2. Clear browser cache")
print("     3. Check if you have permissions to view the field")
print("     4. Restart Django development server")
print()
print("   - For Discord notifications:")
print("     1. Set DISCORD_TOKEN and CHANNEL_ID in your .env file")
print("     2. Make sure your Discord bot has permissions to send messages")
print("     3. Test with: python manage.py test_discord_notifications --test-connection")
