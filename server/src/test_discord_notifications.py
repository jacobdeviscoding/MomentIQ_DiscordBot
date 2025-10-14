#!/usr/bin/env python3
"""
Test script for Discord notification functionality.
Tests Discord bot connection and showcase update notifications.
"""

import os
import sys
import django
from datetime import datetime, timezone

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from services.discord_notifications import DiscordNotificationService
from tiktok.models import ShowcaseUpdate, SampleProductMatch, AffiliateLink
from core.logger import logger


def test_discord_connection():
    """Test Discord bot connection and channel access."""
    print("🔗 Testing Discord Connection")
    print("=" * 50)
    
    discord_service = DiscordNotificationService()
    
    print(f"🤖 Discord Token: {discord_service.discord_token[:20]}...")
    print(f"📢 Channel ID: {discord_service.channel_id}")
    print()
    
    # Test connection
    connection_ok = discord_service.test_connection()
    
    if connection_ok:
        print("✅ Discord connection successful!")
        print("   - Bot authentication: OK")
        print("   - Channel access: OK")
    else:
        print("❌ Discord connection failed!")
        print("   Check your DISCORD_TOKEN and CHANNEL_ID environment variables")
    
    print()
    return connection_ok


def test_username_lookup():
    """Test Discord username lookup functionality."""
    print("👤 Testing Discord Username Lookup")
    print("=" * 50)
    
    discord_service = DiscordNotificationService()
    
    # Test with some sample Discord IDs (these might not exist)
    test_discord_ids = [
        "712070762927751178",  # Example from your codebase
        "123456789012345678",  # Fake ID for testing
        os.getenv('CHANNEL_ID', '123456789012345678')  # Use channel ID from env (won't work as user ID)
    ]
    
    for discord_id in test_discord_ids:
        print(f"🔍 Looking up Discord ID: {discord_id}")
        username = discord_service.get_discord_username(discord_id)
        print(f"   Username: {username}")
        print()


def create_test_showcase_update():
    """Create a test ShowcaseUpdate record for notification testing."""
    print("📝 Creating Test ShowcaseUpdate Record")
    print("=" * 50)

    try:
        from tiktok.models import AffiliateLink, SampleProductMatch

        # Step 1: Create a test SampleProductMatch record (required for AffiliateLink)
        test_sample_match = SampleProductMatch.objects.create(
            creator="test_creator",
            discord_id=os.getenv('TEST_DISCORD_ID', '712070762927751178'),
            product_id="1729466614083719776",
            product_name="Luna Lace Bralette - Premium Quality Test Product",
            shop_name="JadyK Fashion Store",
            campaign_id="test_campaign_123",
            sample_commission_rate=1500,  # 15.00%
            campaign_total_commission_rate=2500,  # 25.00%
            match_status="ACTIVE"
        )

        print(f"✅ Created test SampleProductMatch: ID {test_sample_match.id}")

        # Step 2: Create a test AffiliateLink record (required for ShowcaseUpdate)
        test_affiliate_link = AffiliateLink.objects.create(
            product_id="1729466614083719776",
            campaign_id="test_campaign_123",
            affiliate_link="https://affiliate-us.tiktok.com/api/v1/share/test123456789",
            link_id="test_link_123",
            used_commission_rate=2500,  # 25.00%
            used_in_showcase=True,
            showcase_updated_at=datetime.now(timezone.utc),
            sample_product_match=test_sample_match  # Link to SampleProductMatch
        )

        print(f"✅ Created test AffiliateLink: ID {test_affiliate_link.id}")

        # Step 3: Create a test ShowcaseUpdate record
        test_update = ShowcaseUpdate.objects.create(
            creator="test_creator",
            discord_id=os.getenv('TEST_DISCORD_ID', '712070762927751178'),  # Use env var or example
            product_id="1729466614083719776",
            product_name="Luna Lace Bralette - Premium Quality Test Product",
            shop_name="JadyK Fashion Store",
            old_commission_rate=1500,  # 15.00%
            new_commission_rate=2500,  # 25.00%
            commission_improvement=1000,  # 10.00%
            affiliate_link="https://affiliate-us.tiktok.com/api/v1/share/test123456789",
            link_id="test_link_123",
            replacement_status='COMPLETED',
            replacement_method='AUTOMATIC',
            remove_api_success=True,
            add_api_success=True,
            replacement_started_at=datetime.now(timezone.utc),
            replacement_completed_at=datetime.now(timezone.utc),
            affiliate_link_record=test_affiliate_link,  # Link to the AffiliateLink record
            sample_product_match=test_sample_match  # Link to the SampleProductMatch record
        )
        
        print(f"✅ Created test ShowcaseUpdate: ID {test_update.id}")
        print(f"   Creator: {test_update.creator}")
        print(f"   Product: {test_update.product_name}")
        print(f"   Commission: {test_update.old_commission_rate/100:.2f}% → {test_update.new_commission_rate/100:.2f}%")
        print(f"   Improvement: +{test_update.commission_improvement/100:.2f}%")
        print()
        
        return test_update
        
    except Exception as e:
        print(f"❌ Error creating test ShowcaseUpdate: {e}")
        return None


def test_single_notification(showcase_update):
    """Test sending a single showcase update notification."""
    print("📢 Testing Single Showcase Update Notification")
    print("=" * 50)
    
    if not showcase_update:
        print("❌ No test ShowcaseUpdate available")
        return False
    
    discord_service = DiscordNotificationService()
    
    print(f"📤 Sending notification for ShowcaseUpdate ID: {showcase_update.id}")
    print(f"   Creator: {showcase_update.creator}")
    print(f"   Product: {showcase_update.product_name}")
    print(f"   Commission: {showcase_update.old_commission_rate/100:.2f}% → {showcase_update.new_commission_rate/100:.2f}%")
    print()
    
    success = discord_service.send_showcase_update_notification(showcase_update)
    
    if success:
        print("✅ Single notification sent successfully!")
        print(f"   Check Discord channel: {discord_service.channel_id}")
    else:
        print("❌ Failed to send single notification")
    
    print()
    return success


def test_bulk_notification():
    """Test sending a bulk summary notification."""
    print("📊 Testing Bulk Summary Notification")
    print("=" * 50)
    
    # Get recent ShowcaseUpdate records
    recent_updates = ShowcaseUpdate.objects.filter(
        replacement_status='COMPLETED'
    ).order_by('-replacement_completed_at')[:5]
    
    if not recent_updates.exists():
        print("❌ No completed ShowcaseUpdate records found for bulk testing")
        return False
    
    discord_service = DiscordNotificationService()
    
    print(f"📤 Sending bulk summary for {recent_updates.count()} updates:")
    for update in recent_updates:
        print(f"   • {update.creator}: {update.old_commission_rate/100:.2f}% → {update.new_commission_rate/100:.2f}%")
    print()
    
    success = discord_service.send_bulk_update_summary(
        list(recent_updates), 
        recent_updates.count()
    )
    
    if success:
        print("✅ Bulk summary sent successfully!")
        print(f"   Check Discord channel: {discord_service.channel_id}")
    else:
        print("❌ Failed to send bulk summary")
    
    print()
    return success


def cleanup_test_data():
    """Clean up test ShowcaseUpdate records."""
    print("🧹 Cleaning Up Test Data")
    print("=" * 50)

    try:
        from tiktok.models import AffiliateLink, SampleProductMatch

        # Delete test ShowcaseUpdate records (this will cascade to related records)
        showcase_deleted = ShowcaseUpdate.objects.filter(
            creator="test_creator",
            discord_id=os.getenv('TEST_DISCORD_ID', '712070762927751178')
        ).delete()[0]

        # Delete test AffiliateLink records
        affiliate_deleted = AffiliateLink.objects.filter(
            product_id="1729466614083719776",
            campaign_id="test_campaign_123"
        ).delete()[0]

        # Delete test SampleProductMatch records
        sample_deleted = SampleProductMatch.objects.filter(
            creator="test_creator",
            discord_id=os.getenv('TEST_DISCORD_ID', '712070762927751178'),
            product_id="1729466614083719776"
        ).delete()[0]

        print(f"✅ Cleaned up {showcase_deleted} test ShowcaseUpdate records")
        print(f"✅ Cleaned up {affiliate_deleted} test AffiliateLink records")
        print(f"✅ Cleaned up {sample_deleted} test SampleProductMatch records")

    except Exception as e:
        print(f"❌ Error cleaning up test data: {e}")


def main():
    """Run all Discord notification tests."""
    print("🧪 Discord Notification Service Tests")
    print("=" * 60)
    print()
    
    # Test 1: Discord connection
    connection_ok = test_discord_connection()
    
    if not connection_ok:
        print("❌ Cannot proceed with notification tests - Discord connection failed")
        return
    
    # Test 2: Username lookup
    test_username_lookup()
    
    # Test 3: Create test data
    test_update = create_test_showcase_update()
    
    # Test 4: Single notification
    if test_update:
        test_single_notification(test_update)
    
    # Test 5: Bulk notification
    test_bulk_notification()
    
    # Cleanup
    cleanup_test_data()
    
    print("🎉 Discord notification tests completed!")
    print()
    print("📋 Next Steps:")
    print("1. Check your Discord channel for test messages")
    print("2. Verify the embed formatting looks correct")
    print("3. Test with real showcase updates from your workflow")
    print()
    print("🔧 Environment Variables Used:")
    discord_token = os.getenv('DISCORD_TOKEN')
    channel_id = os.getenv('CHANNEL_ID')
    print(f"   DISCORD_TOKEN: {'Set' if discord_token else 'Not set'}")
    print(f"   CHANNEL_ID: {'Set' if channel_id else 'Not set'}")


if __name__ == "__main__":
    main()
