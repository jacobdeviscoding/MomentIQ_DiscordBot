#!/usr/bin/env python
"""
Simple test script to generate Discord DM logs
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from services.discord_notifications import DiscordNotificationService

def test_dm_logs():
    """Generate test Discord DM logs"""
    
    print("🚀 Generating test Discord DM logs...")
    
    # Initialize Discord service
    discord_service = DiscordNotificationService()
    
    # Test embed
    test_embed = {
        "title": "🎉 Test Discord DM Log",
        "description": "Testing Discord DM logging functionality",
        "color": 0x00ff00,
        "fields": [
            {"name": "Test Status", "value": "✅ Success", "inline": True}
        ]
    }
    
    # Generate test logs directly (this will create the log file)
    discord_service._log_dm_attempt(
        discord_id="1282720847378911234",
        embed=test_embed,
        action="SENT",
        details="Test message sent successfully"
    )
    
    discord_service._log_dm_attempt(
        discord_id="1282720847378911234",
        embed=test_embed,
        action="QUEUED",
        details="Test message queued due to rate limiting"
    )
    
    discord_service._log_dm_attempt(
        discord_id="9876543210987654321",
        embed=test_embed,
        action="FAILED",
        details="Test message failed - user not found"
    )
    
    print("✅ Test Discord DM logs generated!")
    print("📁 Check logs/discord_dm.log file")
    print("🔍 Run: python manage.py discord_logs_simple")

if __name__ == "__main__":
    test_dm_logs()
