#!/usr/bin/env python3
"""
Script to update existing Discord embed messages to show creator usernames instead of Discord IDs.
This will edit the already posted messages in the Discord channel.
"""

import os
import sys
import django
from pathlib import Path
import asyncio
import discord
from discord.ext import commands

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from django.conf import settings
from tiktok.models import ShowcaseUpdate, TTCreator
from core.logger import logger


class DiscordEmbedUpdater:
    def __init__(self):
        self.bot = None
        self.channel = None
    
    async def setup_discord(self):
        """Setup Discord bot connection."""
        intents = discord.Intents.default()
        intents.message_content = True
        
        self.bot = commands.Bot(command_prefix='!', intents=intents)
        
        @self.bot.event
        async def on_ready():
            print(f'✅ Discord bot connected as {self.bot.user}')
            
            # Get the channel
            channel_id = getattr(settings, 'DISCORD_CHANNEL_ID', None)
            if not channel_id:
                print("❌ DISCORD_CHANNEL_ID not found in settings")
                return
            
            self.channel = self.bot.get_channel(int(channel_id))
            if not self.channel:
                print(f"❌ Channel {channel_id} not found")
                return
            
            print(f"✅ Found channel: {self.channel.name}")
            
            # Start updating embeds
            await self.update_embeds()
            
            # Close bot after updating
            await self.bot.close()
    
    async def update_embeds(self):
        """Find and update Discord embed messages."""
        print("🔍 Searching for Discord embed messages to update...")
        
        try:
            # Get recent messages from the channel (last 100 messages)
            messages = []
            async for message in self.channel.history(limit=100):
                if message.author == self.bot.user and message.embeds:
                    messages.append(message)
            
            print(f"📦 Found {len(messages)} embed messages from bot")
            
            updated_count = 0
            
            for message in messages:
                for embed in message.embeds:
                    if embed.title and "Showcase Updated •" in embed.title:
                        # Extract Discord ID from title
                        title_parts = embed.title.split("• ")
                        if len(title_parts) > 1:
                            discord_id = title_parts[1].strip()
                            
                            # Skip if it's already a username (not a numeric Discord ID)
                            if not discord_id.isdigit():
                                print(f"⚠️ Skipping - already has username: {discord_id}")
                                continue
                            
                            # Find creator username for this Discord ID
                            creator_username = await self.get_creator_username(discord_id)
                            
                            if creator_username:
                                # Update the embed title
                                new_title = f"🎉 Showcase Updated • {creator_username}"
                                
                                # Create new embed with updated title
                                new_embed = discord.Embed(
                                    title=new_title,
                                    description=embed.description,
                                    color=embed.color
                                )
                                
                                # Copy fields
                                for field in embed.fields:
                                    new_embed.add_field(
                                        name=field.name,
                                        value=field.value,
                                        inline=field.inline
                                    )
                                
                                # Copy footer
                                if embed.footer:
                                    new_embed.set_footer(text=embed.footer.text)
                                
                                # Copy thumbnail
                                if embed.thumbnail:
                                    new_embed.set_thumbnail(url=embed.thumbnail.url)
                                
                                # Edit the message
                                await message.edit(embed=new_embed)
                                
                                print(f"✅ Updated: {discord_id} → {creator_username}")
                                updated_count += 1
                                
                                # Small delay to avoid rate limits
                                await asyncio.sleep(0.5)
                            else:
                                print(f"⚠️ No creator found for Discord ID: {discord_id}")
            
            print(f"\n📊 Update Results:")
            print(f"   ✅ Messages updated: {updated_count}")
            print(f"   📦 Total messages checked: {len(messages)}")
            
        except Exception as e:
            print(f"❌ Error updating embeds: {e}")
            import traceback
            traceback.print_exc()
    
    async def get_creator_username(self, discord_id):
        """Get creator username from Discord ID."""
        try:
            # Find TTCreator by Discord ID
            creator = TTCreator.objects.filter(
                discord_id__discord_id=discord_id
            ).first()
            
            if creator and creator.username:
                return creator.username
            
            return None
            
        except Exception as e:
            print(f"❌ Error getting creator username for {discord_id}: {e}")
            return None
    
    async def run(self):
        """Run the Discord embed updater."""
        discord_token = getattr(settings, 'DISCORD_BOT_TOKEN', None)
        if not discord_token:
            print("❌ DISCORD_BOT_TOKEN not found in settings")
            return
        
        await self.setup_discord()
        await self.bot.start(discord_token)


async def main():
    """Main function to run the embed updater."""
    print("🔄 Discord Embed Updater - Creator Usernames")
    print("=" * 50)
    
    try:
        updater = DiscordEmbedUpdater()
        await updater.run()
        
        print("\n✅ Embed update completed!")
        
    except Exception as e:
        print(f"❌ Update failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
