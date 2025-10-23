#!/usr/bin/env python3
"""
Simple script to send a test Discord embed notification.
"""

import os
import sys
import django
from datetime import datetime

# Setup Django
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
    django.setup()
except Exception as e:
    print(f"❌ Django setup failed: {e}")
    print("💡 Make sure you're running this from the server/src directory")
    sys.exit(1)

from django.utils import timezone
from tiktok.models import ShowcaseUpdate
from services.discord_notifications import DiscordNotificationService


def send_test_embed():
    """Send a test Discord embed notification"""
    print("🧪 Testing Discord Embed Notification")
    print("=" * 50)
    
    # Check environment
    discord_token = os.getenv('DISCORD_TOKEN')
    channel_id = os.getenv('CHANNEL_ID')
    
    if not discord_token:
        print("❌ DISCORD_TOKEN not set in environment")
        print("💡 Add to your .env file: DISCORD_TOKEN=your_bot_token")
        return False
    
    if not channel_id:
        print("❌ CHANNEL_ID not set in environment")
        print("💡 Add to your .env file: CHANNEL_ID=your_channel_id")
        return False
    
    print(f"✅ Environment configured")
    print(f"   DISCORD_TOKEN: Set (length: {len(discord_token)} chars)")
    print(f"   CHANNEL_ID: {channel_id}")
    print()
    
    # Initialize Discord service
    try:
        discord_service = DiscordNotificationService()
    except Exception as e:
        print(f"❌ Failed to initialize Discord service: {e}")
        return False
    
    # Test connection
    print("🔗 Testing Discord connection...")
    if not discord_service.test_connection():
        print("❌ Discord connection failed")
        return False
    print("✅ Discord connection successful!")
    print()
    
    # Create a sample ShowcaseUpdate record for testing
    print("🔨 Creating sample ShowcaseUpdate record...")
    
    showcase_update = ShowcaseUpdate(
        id=99999,  # Use a high ID to avoid conflicts
        creator='test_creator_demo',
        discord_id='123456789012345678',  # Sample Discord ID
        product_id='demo_product_456',
        product_name='🎧 Premium Wireless Bluetooth Headphones - Noise Cancelling',
        shop_name='TechGadgets Official Store',
        old_commission_rate=800,  # 8.00%
        new_commission_rate=1500,  # 15.00%
        old_commission_percentage=8.00,
        new_commission_percentage=15.00,
        commission_improvement=7.00,
        affiliate_link='https://affiliate.tiktokshop.com/connection/explore?product_id=demo_product_456&creator_id=test_creator_demo&commission=15.00',
        main_image='https://p16-oec-va.ibyteimg.com/tos-maliva-i-o3syd03w52-us/sample-headphones-image.jpg',
        replacement_status='COMPLETED',
        replacement_completed_at=timezone.now(),
        created_at=timezone.now(),
        updated_at=timezone.now()
    )
    
    print("✅ Sample record created (not saved to database)")
    print()
    
    # Display the record details
    print("📋 Sample ShowcaseUpdate Details:")
    print(f"   Creator: {showcase_update.creator}")
    print(f"   Product: {showcase_update.product_name}")
    print(f"   Shop: {showcase_update.shop_name}")
    print(f"   Commission: {showcase_update.old_commission_percentage}% → {showcase_update.new_commission_percentage}% (+{showcase_update.commission_improvement}%)")
    print(f"   Affiliate Link: {showcase_update.affiliate_link[:60]}...")
    print(f"   Main Image: {showcase_update.main_image}")
    print()
    
    # Send the Discord notification
    print("📤 Sending Discord embed notification...")
    
    try:
        success = discord_service.send_showcase_update_notification(showcase_update)
        
        if success:
            print("✅ Discord notification sent successfully!")
            print(f"🔗 Check your Discord channel: {channel_id}")
            print()
            print("📋 The embed should include:")
            print("   🎉 Title: 'Showcase Updated • test_creator_demo'")
            print("   📊 Description: Product name, shop, and commission improvement")
            print("   🖼️ Thumbnail: Product image (if URL is valid)")
            print("   🕐 Timestamp: 'Updated X seconds ago'")
            print("   🔗 Affiliate Link: Truncated link preview")
            print("   📝 Footer: Record ID")
            print("   🟢 Green color (success)")
            return True
        else:
            print("❌ Failed to send Discord notification")
            print("💡 Check Discord bot permissions and channel access")
            return False
            
    except Exception as e:
        print(f"❌ Error sending Discord notification: {e}")
        return False


def send_bulk_summary_test():
    """Send a test bulk summary notification"""
    print("\n🧪 Testing Bulk Summary Notification")
    print("=" * 50)
    
    try:
        discord_service = DiscordNotificationService()
    except Exception as e:
        print(f"❌ Failed to initialize Discord service: {e}")
        return False
    
    # Create sample updates for bulk summary
    sample_updates = []
    for i in range(3):
        update = ShowcaseUpdate(
            id=99990 + i,
            creator=f'creator_{i+1}',
            discord_id=f'12345678901234567{i}',
            product_name=f'Sample Product {i+1}',
            shop_name=f'Shop {i+1}',
            old_commission_percentage=5.0 + i,
            new_commission_percentage=12.0 + i,
            commission_improvement=7.0,
            replacement_completed_at=timezone.now()
        )
        sample_updates.append(update)
    
    print(f"📤 Sending bulk summary for {len(sample_updates)} updates...")
    
    try:
        success = discord_service.send_bulk_update_summary(sample_updates, len(sample_updates))
        
        if success:
            print("✅ Bulk summary notification sent successfully!")
            print("📋 The summary should include:")
            print("   📊 Total updates count")
            print("   👥 List of creators updated")
            print("   📈 Average commission improvement")
            return True
        else:
            print("❌ Failed to send bulk summary notification")
            return False
            
    except Exception as e:
        print(f"❌ Error sending bulk summary: {e}")
        return False


if __name__ == "__main__":
    print("🚀 Discord Embed Test Script")
    print("=" * 60)
    
    # Send single notification test
    single_success = send_test_embed()
    
    # Send bulk summary test
    bulk_success = send_bulk_summary_test()
    
    print("\n📋 Test Results:")
    print(f"   Single Notification: {'✅ Success' if single_success else '❌ Failed'}")
    print(f"   Bulk Summary: {'✅ Success' if bulk_success else '❌ Failed'}")
    
    if single_success or bulk_success:
        print("\n🎉 Check your Discord channel to see the embed(s)!")
    else:
        print("\n⚠️ No notifications were sent successfully")
        print("💡 Check your Discord bot setup and environment variables")
    
    print("\n📋 Next Steps:")
    print("   1. Verify the embed appearance in Discord")
    print("   2. Test with real data using the management command")
    print("   3. Set up automatic notifications for production")
