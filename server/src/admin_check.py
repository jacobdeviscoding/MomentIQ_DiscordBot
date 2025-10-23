# Simple admin check script for Django shell
import os
from django.contrib.admin.sites import site
from tiktok.models import AffiliateLink, ShowcaseUpdate

print("🔍 Checking Admin Configuration...")
print("=" * 50)

# Check AffiliateLink admin
print("1️⃣ AffiliateLink Admin:")
if AffiliateLink in site._registry:
    admin_class = site._registry[AffiliateLink]
    print("   ✅ AffiliateLink is registered in admin")
    
    # Check fieldsets for affiliate_link
    affiliate_link_found = False
    for fieldset_name, fieldset_options in admin_class.fieldsets:
        fields = fieldset_options.get('fields', [])
        if 'affiliate_link' in fields:
            print(f"   ✅ affiliate_link found in '{fieldset_name}' fieldset")
            affiliate_link_found = True
    
    if not affiliate_link_found:
        print("   ❌ affiliate_link NOT found in any fieldset")
    
    # Check readonly fields
    if 'affiliate_link' in admin_class.readonly_fields:
        print("   ⚠️ affiliate_link is in readonly_fields (not editable)")
    else:
        print("   ✅ affiliate_link is editable")
else:
    print("   ❌ AffiliateLink not registered in admin")

print()

# Check ShowcaseUpdate admin
print("2️⃣ ShowcaseUpdate Admin:")
if ShowcaseUpdate in site._registry:
    admin_class = site._registry[ShowcaseUpdate]
    print("   ✅ ShowcaseUpdate is registered in admin")
    
    # Check fieldsets for main_image
    main_image_found = False
    main_image_link_found = False
    
    for fieldset_name, fieldset_options in admin_class.fieldsets:
        fields = fieldset_options.get('fields', [])
        if 'main_image' in fields:
            print(f"   ✅ main_image found in '{fieldset_name}' fieldset")
            main_image_found = True
        if 'main_image_link' in fields:
            print(f"   ✅ main_image_link found in '{fieldset_name}' fieldset")
            main_image_link_found = True
    
    if not main_image_found:
        print("   ❌ main_image NOT found in any fieldset")
    if not main_image_link_found:
        print("   ❌ main_image_link NOT found in any fieldset")
    
    # Check model fields
    model_fields = [field.name for field in ShowcaseUpdate._meta.fields]
    if 'main_image' in model_fields:
        print("   ✅ main_image field exists in model")
    else:
        print("   ❌ main_image field missing from model")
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

# Check data
print("4️⃣ Data Check:")
affiliate_count = AffiliateLink.objects.count()
showcase_count = ShowcaseUpdate.objects.count()

print(f"   📊 AffiliateLink records: {affiliate_count}")
print(f"   📊 ShowcaseUpdate records: {showcase_count}")

if affiliate_count > 0:
    recent = AffiliateLink.objects.first()
    print(f"   📋 Sample AffiliateLink ID: {recent.id}")
    print(f"      - Has affiliate_link: {bool(recent.affiliate_link)}")

if showcase_count > 0:
    recent = ShowcaseUpdate.objects.first()
    print(f"   📋 Sample ShowcaseUpdate ID: {recent.id}")
    if hasattr(recent, 'main_image'):
        print(f"      - Has main_image: {bool(recent.main_image)}")
    else:
        print("      - main_image attribute missing")

print()
print("📋 Next Steps:")
print("   1. If fields are in fieldsets but not visible, try refreshing browser")
print("   2. For Discord: Set DISCORD_TOKEN and CHANNEL_ID in .env file")
print("   3. Test Discord: python manage.py test_discord_notifications --test-connection")
