#!/usr/bin/env python
"""
Test script to generate Discord DM logs by sending test DMs to creators
"""

import os
import sys
import django
from pathlib import Path

# Add the server/src directory to Python path
server_src_path = Path(__file__).parent / "server" / "src"
sys.path.insert(0, str(server_src_path))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from services.creator_dm_service import CreatorDMService
from services.discord_notifications import DiscordNotificationService

def test_creator_dms():
    """Test Discord DM functionality and generate logs"""
    
    print("🚀 Testing Creator Discord DM Functionality...")
    print("=" * 60)
    
    # Initialize services
    creator_dm_service = CreatorDMService()
    discord_service = DiscordNotificationService()
    
    # Test 1: Send a test DM directly
    print("\n1️⃣ Testing Direct DM...")
    test_embed = {
        "title": "🧪 Test Discord DM",
        "description": "This is a test Discord DM to verify the logging system is working",
        "color": 0x00ff00,
        "fields": [
            {
                "name": "🎯 Purpose",
                "value": "Testing Discord DM logging functionality",
                "inline": True
            },
            {
                "name": "📊 Status",
                "value": "✅ Test successful",
                "inline": True
            }
        ],
        "footer": {
            "text": "Test DM • Creator DM Service"
        }
    }
    
    # Send test DM (replace with your Discord ID)
    test_discord_id = "1282720847378911234"  # Replace with actual Discord ID
    success = discord_service.send_dm_to_user(test_discord_id, test_embed)
    
    if success:
        print(f"✅ Test DM sent successfully to {test_discord_id}")
    else:
        print(f"⏳ Test DM queued for {test_discord_id} (rate limited)")
    
    # Test 2: Send daily showcase updates (if any exist)
    print("\n2️⃣ Testing Daily Showcase Updates DMs...")
    dm_results = creator_dm_service.send_daily_showcase_updates_to_creators(hours_back=48)
    
    print(f"📊 Daily Showcase Updates Results:")
    print(f"   👥 Creators messaged: {dm_results['creators_messaged']}")
    print(f"   📦 Total updates: {dm_results['total_updates']}")
    print(f"   📤 DMs sent: {dm_results['dms_sent']}")
    print(f"   ⏳ DMs queued: {dm_results['dms_queued']}")
    print(f"   ❌ DMs failed: {dm_results['dms_failed']}")
    
    # Test 3: Send new sample applications DMs (if any exist)
    print("\n3️⃣ Testing New Sample Applications DMs...")
    sample_results = creator_dm_service.send_new_sample_applications_to_creators(hours_back=48)
    
    print(f"📊 Sample Applications Results:")
    print(f"   👥 Creators messaged: {sample_results['creators_messaged']}")
    print(f"   📦 Total applications: {sample_results['total_applications']}")
    print(f"   📤 DMs sent: {sample_results['dms_sent']}")
    print(f"   ⏳ DMs queued: {sample_results['dms_queued']}")
    print(f"   ❌ DMs failed: {sample_results['dms_failed']}")
    
    # Test 4: Check Discord service stats
    print("\n4️⃣ Discord Service Statistics...")
    stats = discord_service.get_detailed_stats()
    print(f"📊 Discord DM Stats:")
    print(f"   📤 Total attempts: {stats['stats'].get('ATTEMPT', 0)}")
    print(f"   ✅ Sent: {stats['stats'].get('SENT', 0)}")
    print(f"   ⏳ Queued: {stats['stats'].get('QUEUED', 0)}")
    print(f"   🚫 Rate limited: {stats['stats'].get('RATE_LIMITED', 0)}")
    print(f"   ❌ Failed: {stats['stats'].get('FAILED', 0)}")
    print(f"   📋 Current queue size: {stats['current_queue_size']}")
    
    print("\n" + "=" * 60)
    print("✅ Creator DM test completed!")
    print("\n📋 Next Steps:")
    print("1. Check Discord DM logs:")
    print("   python manage.py discord_logs_simple")
    print("2. Check the logs/discord_dm.log file")
    print("3. Verify DMs were received in Discord")

if __name__ == "__main__":
    test_creator_dms()
