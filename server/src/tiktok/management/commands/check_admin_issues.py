"""
Django management command to check admin configuration issues.
"""

import os
from django.core.management.base import BaseCommand
from django.contrib.admin.sites import site
from tiktok.models import AffiliateLink, ShowcaseUpdate


class Command(BaseCommand):
    help = 'Check admin configuration and Discord setup issues'

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🔍 Checking Admin Configuration Issues...')
        )
        self.stdout.write('=' * 60)

        # Check AffiliateLink admin
        self.stdout.write("1️⃣ AffiliateLink Admin:")
        if AffiliateLink in site._registry:
            admin_class = site._registry[AffiliateLink]
            
            # Get all fields from fieldsets
            all_fields = []
            affiliate_link_found = False
            for fieldset_name, fieldset_options in admin_class.fieldsets:
                fields = fieldset_options.get('fields', [])
                all_fields.extend(fields)
                if 'affiliate_link' in fields:
                    self.stdout.write(f"   ✅ affiliate_link found in '{fieldset_name}' fieldset")
                    affiliate_link_found = True
            
            if not affiliate_link_found:
                self.stdout.write("   ❌ affiliate_link NOT found in any fieldset")
            
            # Check readonly fields
            readonly_fields = admin_class.readonly_fields
            if 'affiliate_link' in readonly_fields:
                self.stdout.write("   ⚠️ affiliate_link is in readonly_fields (not editable)")
            else:
                self.stdout.write("   ✅ affiliate_link is editable (not in readonly_fields)")
                
            # Show all fieldsets for debugging
            self.stdout.write("   📋 All fieldsets:")
            for fieldset_name, fieldset_options in admin_class.fieldsets:
                fields = fieldset_options.get('fields', [])
                self.stdout.write(f"      {fieldset_name}: {fields}")
        else:
            self.stdout.write("   ❌ AffiliateLink not registered in admin")

        self.stdout.write("")

        # Check ShowcaseUpdate admin
        self.stdout.write("2️⃣ ShowcaseUpdate Admin:")
        if ShowcaseUpdate in site._registry:
            admin_class = site._registry[ShowcaseUpdate]
            
            # Get all fields from fieldsets
            all_fields = []
            main_image_found = False
            main_image_link_found = False
            
            for fieldset_name, fieldset_options in admin_class.fieldsets:
                fields = fieldset_options.get('fields', [])
                all_fields.extend(fields)
                if 'main_image' in fields:
                    self.stdout.write(f"   ✅ main_image found in '{fieldset_name}' fieldset")
                    main_image_found = True
                if 'main_image_link' in fields:
                    self.stdout.write(f"   ✅ main_image_link found in '{fieldset_name}' fieldset")
                    main_image_link_found = True
            
            if not main_image_found:
                self.stdout.write("   ❌ main_image NOT found in any fieldset")
            if not main_image_link_found:
                self.stdout.write("   ❌ main_image_link NOT found in any fieldset")
                
            # Check if main_image field exists in model
            model_fields = [field.name for field in ShowcaseUpdate._meta.fields]
            if 'main_image' in model_fields:
                self.stdout.write("   ✅ main_image field exists in model")
            else:
                self.stdout.write("   ❌ main_image field missing from model")
        else:
            self.stdout.write("   ❌ ShowcaseUpdate not registered in admin")

        self.stdout.write("")

        # Check Discord environment
        self.stdout.write("3️⃣ Discord Environment:")
        discord_token = os.getenv('DISCORD_TOKEN')
        channel_id = os.getenv('CHANNEL_ID')

        if discord_token:
            self.stdout.write(f"   ✅ DISCORD_TOKEN: Set (length: {len(discord_token)} chars)")
        else:
            self.stdout.write("   ❌ DISCORD_TOKEN: Not set")

        if channel_id:
            self.stdout.write(f"   ✅ CHANNEL_ID: {channel_id}")
        else:
            self.stdout.write("   ❌ CHANNEL_ID: Not set")

        self.stdout.write("")

        # Test Discord connection if environment is set
        if discord_token and channel_id:
            self.stdout.write("4️⃣ Discord Connection Test:")
            try:
                from services.discord_notifications import DiscordNotificationService
                service = DiscordNotificationService()
                connection_ok = service.test_connection()
                
                if connection_ok:
                    self.stdout.write("   ✅ Discord connection successful")
                else:
                    self.stdout.write("   ❌ Discord connection failed")
            except Exception as e:
                self.stdout.write(f"   ❌ Discord connection error: {e}")
        else:
            self.stdout.write("4️⃣ Discord Connection Test: Skipped (environment not set)")

        self.stdout.write("")
        self.stdout.write("📋 Summary:")
        self.stdout.write("   - If affiliate_link field is in fieldsets but you can't see it, try:")
        self.stdout.write("     1. Refresh your browser")
        self.stdout.write("     2. Clear browser cache")
        self.stdout.write("     3. Check if you have permissions to view the field")
        self.stdout.write("     4. Restart Django development server")
        self.stdout.write("")
        self.stdout.write("   - For Discord notifications:")
        self.stdout.write("     1. Set DISCORD_TOKEN and CHANNEL_ID in your .env file")
        self.stdout.write("     2. Make sure your Discord bot has permissions to send messages")
        self.stdout.write("     3. Test with: python manage.py test_discord_notifications --test-connection")
        
        # Check for recent records
        self.stdout.write("")
        self.stdout.write("5️⃣ Data Check:")
        
        affiliate_count = AffiliateLink.objects.count()
        showcase_count = ShowcaseUpdate.objects.count()
        
        self.stdout.write(f"   📊 AffiliateLink records: {affiliate_count}")
        self.stdout.write(f"   📊 ShowcaseUpdate records: {showcase_count}")
        
        if affiliate_count > 0:
            recent_affiliate = AffiliateLink.objects.first()
            self.stdout.write(f"   📋 Sample AffiliateLink: ID {recent_affiliate.id}")
            self.stdout.write(f"      - Creator: {recent_affiliate.creator}")
            self.stdout.write(f"      - Product: {recent_affiliate.product_name[:50]}...")
            self.stdout.write(f"      - Link: {recent_affiliate.affiliate_link[:50]}...")
        
        if showcase_count > 0:
            recent_showcase = ShowcaseUpdate.objects.first()
            self.stdout.write(f"   📋 Sample ShowcaseUpdate: ID {recent_showcase.id}")
            self.stdout.write(f"      - Creator: {recent_showcase.creator}")
            self.stdout.write(f"      - Product: {recent_showcase.product_name[:50]}...")
            if hasattr(recent_showcase, 'main_image') and recent_showcase.main_image:
                self.stdout.write(f"      - Main Image: {recent_showcase.main_image[:50]}...")
            else:
                self.stdout.write("      - Main Image: Not set")
