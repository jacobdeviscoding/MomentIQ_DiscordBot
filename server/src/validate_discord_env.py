#!/usr/bin/env python3
"""
Validate Discord environment variables are properly configured.
"""

import os
import sys


def validate_discord_env():
    """Validate Discord environment variables."""
    print("🔍 Validating Discord Environment Variables")
    print("=" * 50)
    
    # Check required environment variables
    discord_token = os.getenv('DISCORD_TOKEN')
    channel_id = os.getenv('CHANNEL_ID')
    
    errors = []
    warnings = []
    
    # Validate DISCORD_TOKEN
    if not discord_token:
        errors.append("❌ DISCORD_TOKEN is not set")
    elif discord_token == 'your_discord_bot_token_here':
        errors.append("❌ DISCORD_TOKEN is still set to placeholder value")
    elif len(discord_token) < 50:
        warnings.append("⚠️ DISCORD_TOKEN seems too short (should be ~70 characters)")
    else:
        print(f"✅ DISCORD_TOKEN: Set (length: {len(discord_token)} chars)")
    
    # Validate CHANNEL_ID
    if not channel_id:
        errors.append("❌ CHANNEL_ID is not set")
    elif channel_id == 'your_discord_channel_id_here':
        errors.append("❌ CHANNEL_ID is still set to placeholder value")
    elif not channel_id.isdigit():
        errors.append("❌ CHANNEL_ID should be numeric")
    elif len(channel_id) < 17 or len(channel_id) > 20:
        warnings.append("⚠️ CHANNEL_ID length seems unusual (should be 17-20 digits)")
    else:
        print(f"✅ CHANNEL_ID: Set ({channel_id})")
    
    # Check optional TEST_DISCORD_ID
    test_discord_id = os.getenv('TEST_DISCORD_ID')
    if test_discord_id:
        if test_discord_id.isdigit():
            print(f"✅ TEST_DISCORD_ID: Set ({test_discord_id})")
        else:
            warnings.append("⚠️ TEST_DISCORD_ID should be numeric")
    else:
        print("ℹ️ TEST_DISCORD_ID: Not set (optional)")
    
    print()
    
    # Display warnings
    if warnings:
        print("⚠️ Warnings:")
        for warning in warnings:
            print(f"   {warning}")
        print()
    
    # Display errors
    if errors:
        print("❌ Errors:")
        for error in errors:
            print(f"   {error}")
        print()
        print("🔧 To fix these issues:")
        print("1. Copy .env.example to .env")
        print("2. Get your Discord bot token from: https://discord.com/developers/applications")
        print("3. Get your channel ID by enabling Developer Mode in Discord")
        print("4. Update the values in your .env file")
        print()
        return False
    
    print("🎉 All Discord environment variables are properly configured!")
    print()
    print("📋 Next Steps:")
    print("1. Test Discord connection: python manage.py test_discord_notifications --test-connection")
    print("2. Send test notification: python manage.py test_discord_notifications --test-single")
    print()
    return True


def main():
    """Main function."""
    success = validate_discord_env()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
