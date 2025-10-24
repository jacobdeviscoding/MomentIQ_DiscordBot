#!/usr/bin/env python3
"""
Simple script to show Discord ID to Creator Username mapping.
Use this to manually identify which Discord IDs correspond to which creator usernames.
"""

import os
import sys
import django
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.models import TTCreator, ShowcaseUpdate
from core.models import User


def show_discord_id_mapping():
    """Show mapping between Discord IDs and Creator Usernames."""
    print("📋 Discord ID → Creator Username Mapping")
    print("=" * 50)
    
    # Get all creators with Discord IDs
    creators = TTCreator.objects.select_related('discord_id').all()
    
    print(f"📦 Found {creators.count()} creators")
    print()
    
    mapping = {}
    
    for creator in creators:
        try:
            if creator.discord_id and hasattr(creator.discord_id, 'discord_id'):
                discord_id = str(creator.discord_id.discord_id)
                username = creator.username
                
                mapping[discord_id] = username
                
                print(f"Discord ID: {discord_id}")
                print(f"Username:  {username}")
                print(f"Creator:   {creator}")
                print("-" * 30)
                
        except Exception as e:
            print(f"❌ Error processing creator {creator.id}: {e}")
    
    print(f"\n📊 Total mappings: {len(mapping)}")
    
    # Show recent showcase updates that might need updating
    print(f"\n📋 Recent Showcase Updates (last 10):")
    print("=" * 50)
    
    recent_updates = ShowcaseUpdate.objects.order_by('-replacement_completed_at')[:10]
    
    for update in recent_updates:
        discord_id = update.discord_id
        creator_username = mapping.get(discord_id, "❌ Not Found")
        
        print(f"Update ID: {update.id}")
        print(f"Discord ID: {discord_id}")
        print(f"Creator Username: {creator_username}")
        print(f"Product: {update.product_name}")
        print(f"Date: {update.replacement_completed_at}")
        print("-" * 30)
    
    # Generate Discord message update commands
    print(f"\n💡 Manual Discord Message Update Guide:")
    print("=" * 50)
    print("1. Go to your Discord channel")
    print("2. Find messages with titles like: '🎉 Showcase Updated • 1234567890'")
    print("3. Edit them to show usernames instead:")
    print()
    
    for discord_id, username in list(mapping.items())[:5]:
        print(f"   Change: '🎉 Showcase Updated • {discord_id}'")
        print(f"   To:     '🎉 Showcase Updated • {username}'")
        print()
    
    return mapping


if __name__ == "__main__":
    try:
        mapping = show_discord_id_mapping()
        
        print("✅ Mapping completed!")
        print("💡 Use this information to manually update Discord messages")
        print("💡 Or run update_discord_embeds_with_usernames.py for automatic updates")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
