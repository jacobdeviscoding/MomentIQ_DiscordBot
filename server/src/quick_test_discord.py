#!/usr/bin/env python3
"""
Quick test for Discord notifications.
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

def test_discord():
    print("🧪 Quick Discord Test")
    print("=" * 30)
    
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
    
    # Test connection
    try:
        from services.discord_notifications import DiscordNotificationService
        service = DiscordNotificationService()
        
        print("🔗 Testing connection...")
        if service.test_connection():
            print("✅ Discord connection successful!")
            return True
        else:
            print("❌ Discord connection failed")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    test_discord()
