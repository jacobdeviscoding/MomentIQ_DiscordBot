"""
Delete Today's Discord Messages

This script deletes Discord notification messages that were sent today.
Run this to clean up Discord embeds that were sent with buggy data.
"""

import os
import sys
import django
from datetime import date, datetime

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from enhanced_discord_service import EnhancedDiscordNotificationService

def delete_todays_discord_messages():
    """Delete all Discord bot messages from today."""
    
    print("🗑️ Deleting Today's Discord Messages")
    print("=" * 50)
    
    today = date.today()
    print(f"🎯 Target date: {today}")
    
    try:
        # Initialize enhanced Discord service
        discord_service = EnhancedDiscordNotificationService()
        print("✅ Discord service initialized")
        
        # Delete today's bot messages
        print(f"\n🔍 Searching for bot messages from {today}...")
        result = discord_service.delete_bot_messages_from_today()
        
        if result['success']:
            print(f"✅ Deletion completed!")
            print(f"   📊 Results:")
            print(f"     - Messages found: {result['total_found']}")
            print(f"     - Successfully deleted: {result['deleted_count']}")
            print(f"     - Failed to delete: {result['failed_count']}")
            
            if result['deleted_count'] > 0:
                print(f"\n🎉 Successfully removed {result['deleted_count']} Discord messages from today!")
            else:
                print(f"\n💡 No messages found to delete (this is normal if no notifications were sent today)")
                
        else:
            print(f"❌ Failed to delete messages: {result.get('error', 'Unknown error')}")
            
            # Provide manual instructions
            print(f"\n📋 Manual Deletion Instructions:")
            print(f"   1. Go to your Discord channel")
            print(f"   2. Look for messages with titles like: '🎉 Showcase Updated • username'")
            print(f"   3. Right-click each message → Delete Message")
            print(f"   4. Or use Discord search: 'from:YourBotName after:{today}'")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        
        print(f"\n📋 Manual Deletion Instructions:")
        print(f"   Since automatic deletion failed, please manually delete the messages:")
        print(f"   1. Go to your Discord channel")
        print(f"   2. Look for messages from today with showcase update notifications")
        print(f"   3. Right-click each message → Delete Message")
        print(f"   4. Focus on messages with green embeds and titles like '🎉 Showcase Updated'")

def preview_todays_messages():
    """Preview today's Discord messages before deletion."""
    
    print("🔍 Previewing Today's Discord Messages")
    print("=" * 50)
    
    today = date.today()
    print(f"🎯 Target date: {today}")
    
    try:
        # Initialize Discord service
        discord_service = EnhancedDiscordNotificationService()
        
        # Get recent messages
        print(f"\n📥 Fetching recent messages...")
        messages = discord_service.get_recent_messages(50)
        
        if not messages:
            print("❌ Could not retrieve messages")
            return
        
        # Filter for today's bot messages
        bot_messages_today = []
        
        for msg in messages:
            # Parse timestamp
            msg_timestamp = datetime.fromisoformat(msg['timestamp'].replace('Z', '+00:00'))
            msg_date = msg_timestamp.date()
            
            # Check if it's from today and looks like a showcase update
            if (msg_date == today and 
                (msg['author'].get('bot', False) or 
                 any('Showcase Updated' in embed.get('title', '') for embed in msg.get('embeds', [])))):
                bot_messages_today.append(msg)
        
        print(f"📊 Found {len(bot_messages_today)} bot messages from today:")
        
        if len(bot_messages_today) == 0:
            print("   ✅ No bot messages found from today")
            return
        
        # Show preview of messages
        for i, msg in enumerate(bot_messages_today):
            print(f"\n   Message #{i+1}:")
            print(f"     ID: {msg['id']}")
            print(f"     Time: {msg['timestamp']}")
            print(f"     Author: {msg['author'].get('username', 'Unknown')}")
            
            # Show embed titles
            for embed in msg.get('embeds', []):
                if embed.get('title'):
                    print(f"     Title: {embed['title']}")
                if embed.get('description'):
                    desc_preview = embed['description'][:100] + "..." if len(embed['description']) > 100 else embed['description']
                    print(f"     Description: {desc_preview}")
        
        print(f"\n💡 To delete these messages, run:")
        print(f"   python delete_todays_discord_messages.py --delete")
        
    except Exception as e:
        print(f"❌ Error previewing messages: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--delete":
        delete_todays_discord_messages()
    elif len(sys.argv) > 1 and sys.argv[1] == "--preview":
        preview_todays_messages()
    else:
        print("🤖 Discord Message Management")
        print("=" * 40)
        print("Usage:")
        print("  python delete_todays_discord_messages.py --preview   # Preview messages")
        print("  python delete_todays_discord_messages.py --delete    # Delete messages")
        print()
        print("This script helps you remove Discord notification messages that were sent today.")
        print("Useful for cleaning up messages sent with buggy data before re-running cron jobs.")
        print()
        
        # Run preview by default
        preview_todays_messages()
