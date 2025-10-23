#!/usr/bin/env python3
"""
Test script to check admin configuration and Discord notifications.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.admin.sites import site
from tiktok.models import AffiliateLink, ShowcaseUpdate


def check_affiliate_link_admin():
    """Check AffiliateLink admin configuration"""
    print("🔍 Checking AffiliateLink Admin Configuration...")
    print("=" * 60)
    
    try:
        if AffiliateLink in site._registry:
            admin_class = site._registry[AffiliateLink]
            print("✅ AffiliateLink is registered in admin")
            
            # Check fieldsets
            print("\n📋 Fieldsets:")
            for fieldset_name, fieldset_options in admin_class.fieldsets:
                print(f"   📁 {fieldset_name}:")
                fields = fieldset_options.get('fields', [])
                for field in fields:
                    print(f"      - {field}")
            
            # Check list_display
            print(f"\n📊 List Display Fields ({len(admin_class.list_display)}):")
            for field in admin_class.list_display:
                print(f"   - {field}")
            
            # Check if affiliate_link field is visible
            all_fields = []
            for fieldset_name, fieldset_options in admin_class.fieldsets:
                all_fields.extend(fieldset_options.get('fields', []))
            
            if 'affiliate_link' in all_fields:
                print("\n✅ affiliate_link field is in fieldsets")
            else:
                print("\n❌ affiliate_link field is NOT in fieldsets")
            
            return True
        else:
            print("❌ AffiliateLink is not registered in admin")
            return False
    except Exception as e:
        print(f"❌ Error checking admin: {e}")
        return False


def check_showcase_update_admin():
    """Check ShowcaseUpdate admin configuration"""
    print("\n🔍 Checking ShowcaseUpdate Admin Configuration...")
    print("=" * 60)
    
    try:
        if ShowcaseUpdate in site._registry:
            admin_class = site._registry[ShowcaseUpdate]
            print("✅ ShowcaseUpdate is registered in admin")
            
            # Check if main_image is in fieldsets
            all_fields = []
            for fieldset_name, fieldset_options in admin_class.fieldsets:
                all_fields.extend(fieldset_options.get('fields', []))
            
            if 'main_image' in all_fields:
                print("✅ main_image field is in fieldsets")
            else:
                print("❌ main_image field is NOT in fieldsets")
            
            if 'main_image_link' in all_fields:
                print("✅ main_image_link field is in fieldsets")
            else:
                print("❌ main_image_link field is NOT in fieldsets")
            
            return True
        else:
            print("❌ ShowcaseUpdate is not registered in admin")
            return False
    except Exception as e:
        print(f"❌ Error checking admin: {e}")
        return False


def test_discord_connection():
    """Test Discord connection"""
    print("\n🔍 Testing Discord Connection...")
    print("=" * 60)
    
    try:
        # Check environment variables
        discord_token = os.getenv('DISCORD_TOKEN')
        channel_id = os.getenv('CHANNEL_ID')
        
        if not discord_token:
            print("❌ DISCORD_TOKEN environment variable not set")
            return False
        
        if not channel_id:
            print("❌ CHANNEL_ID environment variable not set")
            return False
        
        print(f"✅ DISCORD_TOKEN: Set (length: {len(discord_token)} chars)")
        print(f"✅ CHANNEL_ID: {channel_id}")
        
        # Test Discord service
        from services.discord_notifications import DiscordNotificationService
        discord_service = DiscordNotificationService()
        
        print("\n🔗 Testing Discord connection...")
        connection_ok = discord_service.test_connection()
        
        if connection_ok:
            print("✅ Discord connection successful!")
        else:
            print("❌ Discord connection failed!")
        
        return connection_ok
        
    except Exception as e:
        print(f"❌ Error testing Discord: {e}")
        return False


def test_discord_notification():
    """Test sending a Discord notification"""
    print("\n🔍 Testing Discord Notification...")
    print("=" * 60)
    
    try:
        from services.discord_notifications import DiscordNotificationService
        from django.utils import timezone
        
        # Check if we have any ShowcaseUpdate records
        recent_update = ShowcaseUpdate.objects.filter(
            replacement_status='COMPLETED'
        ).first()
        
        if not recent_update:
            print("❌ No completed ShowcaseUpdate records found for testing")
            print("💡 Create a test record or run the showcase replacement process first")
            return False
        
        print(f"📋 Found test record: {recent_update.id}")
        print(f"   Creator: {recent_update.creator}")
        print(f"   Product: {recent_update.product_name[:50]}...")
        
        discord_service = DiscordNotificationService()
        success = discord_service.send_showcase_update_notification(recent_update)
        
        if success:
            print("✅ Discord notification sent successfully!")
        else:
            print("❌ Failed to send Discord notification")
        
        return success
        
    except Exception as e:
        print(f"❌ Error testing Discord notification: {e}")
        return False


def main():
    """Main test function"""
    print("🧪 Testing Admin Configuration and Discord Notifications...")
    print("=" * 80)
    
    # Test admin configurations
    affiliate_admin_ok = check_affiliate_link_admin()
    showcase_admin_ok = check_showcase_update_admin()
    
    # Test Discord functionality
    discord_connection_ok = test_discord_connection()
    discord_notification_ok = False
    
    if discord_connection_ok:
        discord_notification_ok = test_discord_notification()
    
    # Summary
    print("\n📋 Summary:")
    print("=" * 60)
    print(f"   AffiliateLink Admin: {'✅' if affiliate_admin_ok else '❌'}")
    print(f"   ShowcaseUpdate Admin: {'✅' if showcase_admin_ok else '❌'}")
    print(f"   Discord Connection: {'✅' if discord_connection_ok else '❌'}")
    print(f"   Discord Notification: {'✅' if discord_notification_ok else '❌'}")
    
    if affiliate_admin_ok and showcase_admin_ok and discord_connection_ok:
        print("\n🎉 All tests passed!")
        if discord_notification_ok:
            print("   Check your Discord channel for the test notification!")
    else:
        print("\n⚠️ Some issues found that need to be resolved.")
    
    return affiliate_admin_ok and showcase_admin_ok and discord_connection_ok


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
