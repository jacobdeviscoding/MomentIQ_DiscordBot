"""
Delete ALL Discord Messages

This script deletes ALL Discord notification messages (embeds) from the channel,
not just today's messages. Use this to completely clean up the Discord channel.
"""

import os
import requests
import time
from datetime import datetime

# Discord API setup
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
CHANNEL_ID = os.getenv('CHANNEL_ID')
BASE_URL = "https://discord.com/api/v10"

print("🗑️ Deleting ALL Discord Messages (Complete Cleanup)")
print("=" * 60)

if not DISCORD_TOKEN or not CHANNEL_ID:
    print("❌ Missing DISCORD_TOKEN or CHANNEL_ID environment variables")
    print("Please check your .env file")
    exit(1)
else:
    print(f"✅ Discord token and channel ID found")
    print(f"📍 Channel ID: {CHANNEL_ID}")

def get_all_bot_messages(max_messages=2000):
    """Get ALL bot messages from the Discord channel, handling pagination."""
    all_messages = []
    last_message_id = None
    
    print(f"🔍 Fetching ALL bot messages from channel...")
    
    while len(all_messages) < max_messages:
        try:
            headers = {
                'Authorization': f'Bot {DISCORD_TOKEN}',
                'Content-Type': 'application/json'
            }
            
            # Build URL with pagination
            url = f"{BASE_URL}/channels/{CHANNEL_ID}/messages?limit=100"
            if last_message_id:
                url += f"&before={last_message_id}"
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code != 200:
                print(f"❌ API Error: {response.status_code} - {response.text}")
                break
            
            messages = response.json()
            
            if not messages:
                print("📄 No more messages to fetch")
                break
            
            # Filter for bot messages or showcase update messages
            bot_messages = []
            
            for msg in messages:
                try:
                    # Check if it's a bot message or has showcase update embeds
                    is_bot_message = msg['author'].get('bot', False)
                    has_showcase_embed = any('Showcase Updated' in embed.get('title', '') 
                                           for embed in msg.get('embeds', []))
                    has_embed = len(msg.get('embeds', [])) > 0
                    
                    if is_bot_message or has_showcase_embed or has_embed:
                        bot_messages.append(msg)
                    
                except Exception as e:
                    continue
            
            all_messages.extend(bot_messages)
            last_message_id = messages[-1]['id']
            
            print(f"   📥 Batch: {len(bot_messages)} bot messages (total: {len(all_messages)})")
            
            # Small delay to avoid rate limits
            time.sleep(0.5)
            
        except Exception as e:
            print(f"❌ Error fetching messages: {e}")
            break
    
    return all_messages

def delete_message(message_id):
    """Delete a Discord message by ID."""
    try:
        headers = {
            'Authorization': f'Bot {DISCORD_TOKEN}',
            'Content-Type': 'application/json'
        }
        
        response = requests.delete(
            f"{BASE_URL}/channels/{CHANNEL_ID}/messages/{message_id}",
            headers=headers,
            timeout=10
        )
        
        return response.status_code == 204
        
    except Exception as e:
        return False

def bulk_delete_messages(message_ids):
    """Bulk delete messages (Discord allows bulk delete for messages < 14 days old)."""
    if len(message_ids) < 2:
        return False
    
    try:
        headers = {
            'Authorization': f'Bot {DISCORD_TOKEN}',
            'Content-Type': 'application/json'
        }
        
        # Discord bulk delete endpoint (max 100 messages at a time)
        chunks = [message_ids[i:i+100] for i in range(0, len(message_ids), 100)]
        
        for chunk in chunks:
            if len(chunk) < 2:
                # Use individual delete for single messages
                for msg_id in chunk:
                    delete_message(msg_id)
                continue
            
            payload = {
                "messages": chunk
            }
            
            response = requests.post(
                f"{BASE_URL}/channels/{CHANNEL_ID}/messages/bulk-delete",
                headers=headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 204:
                print(f"   ✅ Bulk deleted {len(chunk)} messages")
            else:
                print(f"   ❌ Bulk delete failed: {response.status_code}")
                # Fall back to individual deletion
                for msg_id in chunk:
                    delete_message(msg_id)
            
            time.sleep(1)  # Rate limiting
        
        return True
        
    except Exception as e:
        print(f"❌ Bulk delete error: {e}")
        return False

# Fetch all bot messages
bot_messages = get_all_bot_messages(max_messages=5000)

print(f"\n📊 Found {len(bot_messages)} bot messages total")

if len(bot_messages) == 0:
    print("✅ No bot messages found - channel is already clean")
    exit(0)

# Group messages by date for preview
messages_by_date = {}
recent_messages = []  # Messages < 14 days old (can be bulk deleted)
old_messages = []     # Messages >= 14 days old (must be individually deleted)

cutoff_date = datetime.now().timestamp() - (14 * 24 * 60 * 60)  # 14 days ago

for msg in bot_messages:
    try:
        msg_timestamp = datetime.fromisoformat(msg['timestamp'].replace('Z', '+00:00'))
        msg_date = msg_timestamp.date()
        
        if msg_date not in messages_by_date:
            messages_by_date[msg_date] = []
        messages_by_date[msg_date].append(msg)
        
        # Categorize by age for deletion strategy
        if msg_timestamp.timestamp() > cutoff_date:
            recent_messages.append(msg['id'])
        else:
            old_messages.append(msg['id'])
        
    except Exception as e:
        old_messages.append(msg['id'])  # Default to individual deletion

# Show preview
print(f"\n📋 Messages by date:")
for msg_date, msgs in sorted(messages_by_date.items(), reverse=True):
    print(f"   {msg_date}: {len(msgs)} messages")

print(f"\n📊 Deletion strategy:")
print(f"   Recent messages (< 14 days): {len(recent_messages)} (bulk delete)")
print(f"   Old messages (>= 14 days): {len(old_messages)} (individual delete)")

# Show preview of first few messages
print(f"\n📋 Preview of messages to delete (showing first 5):")
for i, msg in enumerate(bot_messages[:5]):
    print(f"   #{i+1}: ID {msg['id']}")
    print(f"        Time: {msg['timestamp']}")
    print(f"        Author: {msg['author'].get('username', 'Unknown')}")
    
    # Show embed titles
    for embed in msg.get('embeds', []):
        if embed.get('title'):
            print(f"        Title: {embed['title']}")
    print()

if len(bot_messages) > 5:
    print(f"   ... and {len(bot_messages) - 5} more messages")

print(f"\n⚠️  DANGER: This will delete ALL {len(bot_messages)} Discord messages!")
print(f"🚨 This action CANNOT be undone!")
print(f"📝 Type exactly: DELETE ALL MESSAGES")

confirm = input(f"❓ Delete ALL {len(bot_messages)} messages? Type 'DELETE ALL MESSAGES' to confirm: ").strip()

if confirm == 'DELETE ALL MESSAGES':
    print(f"\n🗑️ Deleting ALL {len(bot_messages)} messages...")
    print("⏳ This may take several minutes...")
    
    deleted_count = 0
    failed_count = 0
    
    # First, try bulk delete for recent messages
    if recent_messages:
        print(f"\n📦 Bulk deleting {len(recent_messages)} recent messages...")
        if bulk_delete_messages(recent_messages):
            deleted_count += len(recent_messages)
            print(f"   ✅ Bulk deleted {len(recent_messages)} recent messages")
        else:
            print(f"   ❌ Bulk delete failed, falling back to individual deletion")
            # Fall back to individual deletion
            for i, msg_id in enumerate(recent_messages):
                if i % 50 == 0:
                    print(f"   Progress: {i+1}/{len(recent_messages)} recent messages")
                
                if delete_message(msg_id):
                    deleted_count += 1
                else:
                    failed_count += 1
                
                time.sleep(0.6)
    
    # Then, individually delete old messages
    if old_messages:
        print(f"\n🔄 Individually deleting {len(old_messages)} old messages...")
        for i, msg_id in enumerate(old_messages):
            if i % 50 == 0:
                print(f"   Progress: {i+1}/{len(old_messages)} old messages")
            
            if delete_message(msg_id):
                deleted_count += 1
            else:
                failed_count += 1
            
            time.sleep(0.6)
    
    print(f"\n🎉 Deletion complete!")
    print(f"   ✅ Successfully deleted: {deleted_count}")
    print(f"   ❌ Failed to delete: {failed_count}")
    
    if deleted_count > 0:
        print(f"\n✨ Successfully removed {deleted_count} Discord messages!")
        print(f"🧹 Discord channel is now completely clean")
        print(f"🚀 Future notifications will be the only messages in the channel")
    
else:
    print(f"⏭️ Deletion cancelled (you typed: '{confirm}')")
    print(f"💡 To delete ALL messages, type exactly: DELETE ALL MESSAGES")

print(f"\n✅ Discord message cleanup complete!")
