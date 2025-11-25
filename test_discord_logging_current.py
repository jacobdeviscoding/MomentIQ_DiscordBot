"""
Test Discord DM logging with your current setup
Run this in Django shell: python manage.py shell < test_discord_logging_current.py
"""

import os
import sys
from datetime import datetime

# Add the src directory to Python path
sys.path.append('/app/src')

try:
    from services.discord_notifications import DiscordNotificationService
    from core.logger import logger
    
    print("✅ Successfully imported Discord services")
    
    # Test the enhanced logging
    print("\n🧪 Testing Discord DM with enhanced logging...")
    
    # Initialize service
    discord_service = DiscordNotificationService()
    
    # Check if the enhanced logging methods exist
    if hasattr(discord_service, 'get_detailed_stats'):
        print("✅ Enhanced logging methods available")
        
        # Get current stats
        stats = discord_service.get_detailed_stats()
        print(f"📊 Current stats: {stats}")
        
    else:
        print("⚠️  Enhanced logging methods not available - using basic logging")
    
    # Test DM sending with logging
    test_embed = {
        "title": "🧪 Test Discord DM Logging",
        "description": "Testing the enhanced logging system",
        "color": 0x00ff00,
        "fields": [
            {
                "name": "Test Time",
                "value": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "inline": True
            },
            {
                "name": "Status",
                "value": "Testing logging",
                "inline": True
            }
        ]
    }
    
    # Test with a Discord ID (replace with your actual Discord ID)
    test_discord_id = "1282720847378911234"
    
    print(f"\n📤 Sending test DM to {test_discord_id}...")
    
    # Send the test DM
    success = discord_service.send_dm_to_user(test_discord_id, test_embed)
    
    if success:
        print("✅ Test DM sent successfully!")
    else:
        print("⏳ Test DM queued (rate limited)")
    
    # Check queue status
    queue_size = len(discord_service.message_queue)
    print(f"📋 Current queue size: {queue_size}")
    
    if queue_size > 0:
        print("📝 Queued messages:")
        for i, msg in enumerate(discord_service.message_queue):
            print(f"   {i+1}. User: {msg['discord_id']}, Time: {msg['timestamp']}")
    
    # Test multiple messages to trigger rate limiting
    print(f"\n🔄 Testing rate limiting with multiple messages...")
    
    for i in range(3):
        test_embed_multi = {
            "title": f"🧪 Test Message #{i+1}",
            "description": f"Testing rate limiting - message {i+1}",
            "color": 0x0099ff
        }
        
        success = discord_service.send_dm_to_user(test_discord_id, test_embed_multi)
        status = "✅ Sent" if success else "⏳ Queued"
        print(f"   Message {i+1}: {status}")
    
    # Final stats
    final_queue_size = len(discord_service.message_queue)
    print(f"\n📊 Final Results:")
    print(f"   Queue size: {final_queue_size}")
    
    if hasattr(discord_service, 'get_detailed_stats'):
        final_stats = discord_service.get_detailed_stats()
        print(f"   Total attempts: {final_stats['stats'].get('total_attempts', 0)}")
        print(f"   Successful sends: {final_stats['stats'].get('successful_sends', 0)}")
        print(f"   Queued messages: {final_stats['stats'].get('queued_messages', 0)}")
        print(f"   Failed sends: {final_stats['stats'].get('failed_sends', 0)}")
    
    print(f"\n💡 To view logs, run:")
    print(f"   python manage.py discord_logs_simple")
    print(f"   python manage.py discord_logs_simple --action SENT")
    print(f"   python manage.py discord_logs_simple --discord-id {test_discord_id}")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Make sure you're running this from the correct directory")
    
except Exception as e:
    print(f"❌ Error during testing: {e}")
    import traceback
    traceback.print_exc()

print(f"\n🎉 Discord DM logging test completed!")
print(f"Check your Discord DMs and log files for results.")
