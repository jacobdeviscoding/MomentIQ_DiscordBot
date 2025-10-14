"""
Discord notification service for TikTok showcase product updates.
Sends notifications when showcase products are replaced with higher commission rates.
"""

import os
import requests
from typing import Dict, Any, Optional
from core.logger import logger
from django.conf import settings


class DiscordNotificationService:
    """Service for sending Discord notifications about showcase product updates."""
    
    def __init__(self):
        self.discord_token = os.getenv('DISCORD_TOKEN')
        self.channel_id = os.getenv('CHANNEL_ID')
        self.base_url = "https://discord.com/api/v10"

        # Validate required environment variables
        if not self.discord_token:
            raise ValueError("DISCORD_TOKEN environment variable is required")
        if not self.channel_id:
            raise ValueError("CHANNEL_ID environment variable is required")
        
    def get_discord_username(self, discord_id: str) -> str:
        """
        Get Discord username from Discord user ID.
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            Discord username or fallback string
        """
        try:
            headers = {
                'Authorization': f'Bot {self.discord_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(
                f"{self.base_url}/users/{discord_id}",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                user_data = response.json()
                username = user_data.get('username', f'User-{discord_id}')
                discriminator = user_data.get('discriminator', '0000')
                
                # Handle new username format (discriminator is '0' for new usernames)
                if discriminator == '0':
                    return f"@{username}"
                else:
                    return f"{username}#{discriminator}"
            else:
                logger.warning(f"Failed to get Discord username for {discord_id}: {response.status_code}")
                return f"User-{discord_id}"
                
        except Exception as e:
            logger.error(f"Error getting Discord username for {discord_id}: {e}")
            return f"User-{discord_id}"
    
    def send_showcase_update_notification(self, showcase_update: 'ShowcaseUpdate') -> bool:
        """
        Send Discord notification for successful showcase product replacement.
        
        Args:
            showcase_update: ShowcaseUpdate instance with replacement details
            
        Returns:
            bool: True if notification sent successfully, False otherwise
        """
        try:
            # Get Discord username
            discord_username = self.get_discord_username(showcase_update.discord_id)
            
            # Calculate commission rates as percentages
            old_commission_pct = showcase_update.old_commission_rate / 100
            new_commission_pct = showcase_update.new_commission_rate / 100
            improvement_pct = showcase_update.commission_improvement / 100
            
            # Create embed message
            embed = {
                "title": "🎉 Showcase Product Updated!",
                "description": f"Successfully replaced showcase product with higher commission rate!",
                "color": 0x00ff00,  # Green color
                "fields": [
                    {
                        "name": "👤 Creator",
                        "value": f"{discord_username} (`{showcase_update.creator}`)",
                        "inline": True
                    },
                    {
                        "name": "🛍️ Product",
                        "value": f"**{showcase_update.product_name}**\nShop: {showcase_update.shop_name}",
                        "inline": True
                    },
                    {
                        "name": "📊 Commission Update",
                        "value": f"**{old_commission_pct:.2f}%** → **{new_commission_pct:.2f}%**\n🚀 **+{improvement_pct:.2f}%** improvement!",
                        "inline": False
                    },
                    {
                        "name": "🔗 Product ID",
                        "value": f"`{showcase_update.product_id}`",
                        "inline": True
                    },
                    {
                        "name": "⚡ Method",
                        "value": showcase_update.replacement_method.title(),
                        "inline": True
                    },
                    {
                        "name": "🕐 Updated",
                        "value": f"<t:{int(showcase_update.replacement_completed_at.timestamp())}:R>",
                        "inline": True
                    }
                ],
                "footer": {
                    "text": f"Showcase Update ID: {showcase_update.id}"
                },
                "timestamp": showcase_update.replacement_completed_at.isoformat()
            }
            
            # Add affiliate link if available (truncated for security)
            if showcase_update.affiliate_link:
                link_preview = showcase_update.affiliate_link[:50] + "..." if len(showcase_update.affiliate_link) > 50 else showcase_update.affiliate_link
                embed["fields"].append({
                    "name": "🔗 Affiliate Link",
                    "value": f"`{link_preview}`",
                    "inline": False
                })
            
            # Send message to Discord channel
            return self._send_embed_to_channel(embed)
            
        except Exception as e:
            logger.error(f"Error sending showcase update notification: {e}")
            return False
    
    def send_bulk_update_summary(self, updates: list, total_processed: int) -> bool:
        """
        Send summary notification for bulk showcase updates.
        
        Args:
            updates: List of ShowcaseUpdate instances
            total_processed: Total number of products processed
            
        Returns:
            bool: True if notification sent successfully, False otherwise
        """
        try:
            successful_updates = [u for u in updates if u.replacement_status == 'COMPLETED']
            failed_updates = [u for u in updates if u.replacement_status == 'FAILED']
            
            # Calculate total commission improvement
            total_improvement = sum(u.commission_improvement for u in successful_updates) / 100
            
            embed = {
                "title": "📊 Daily Showcase Update Summary",
                "description": f"Processed {total_processed} showcase products for commission improvements",
                "color": 0x0099ff,  # Blue color
                "fields": [
                    {
                        "name": "✅ Successful Updates",
                        "value": str(len(successful_updates)),
                        "inline": True
                    },
                    {
                        "name": "❌ Failed Updates", 
                        "value": str(len(failed_updates)),
                        "inline": True
                    },
                    {
                        "name": "📈 Total Commission Improvement",
                        "value": f"+{total_improvement:.2f}%",
                        "inline": True
                    }
                ],
                "footer": {
                    "text": "Daily Showcase Optimization Complete"
                }
            }
            
            # Add details for successful updates (limit to 10)
            if successful_updates:
                update_details = []
                for update in successful_updates[:10]:
                    discord_username = self.get_discord_username(update.discord_id)
                    old_pct = update.old_commission_rate / 100
                    new_pct = update.new_commission_rate / 100
                    improvement_pct = update.commission_improvement / 100
                    
                    update_details.append(
                        f"• {discord_username}: {old_pct:.2f}% → {new_pct:.2f}% (+{improvement_pct:.2f}%)"
                    )
                
                if len(successful_updates) > 10:
                    update_details.append(f"... and {len(successful_updates) - 10} more")
                
                embed["fields"].append({
                    "name": "🎯 Recent Updates",
                    "value": "\n".join(update_details),
                    "inline": False
                })
            
            return self._send_embed_to_channel(embed)
            
        except Exception as e:
            logger.error(f"Error sending bulk update summary: {e}")
            return False
    
    def _send_embed_to_channel(self, embed: Dict[str, Any]) -> bool:
        """
        Send embed message to Discord channel.
        
        Args:
            embed: Discord embed dictionary
            
        Returns:
            bool: True if sent successfully, False otherwise
        """
        try:
            headers = {
                'Authorization': f'Bot {self.discord_token}',
                'Content-Type': 'application/json'
            }
            
            payload = {
                "embeds": [embed]
            }
            
            response = requests.post(
                f"{self.base_url}/channels/{self.channel_id}/messages",
                headers=headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"Successfully sent Discord notification to channel {self.channel_id}")
                return True
            else:
                logger.error(f"Failed to send Discord notification: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending Discord embed: {e}")
            return False
    
    def test_connection(self) -> bool:
        """
        Test Discord bot connection and channel access.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            headers = {
                'Authorization': f'Bot {self.discord_token}',
                'Content-Type': 'application/json'
            }
            
            # Test bot user info
            response = requests.get(
                f"{self.base_url}/users/@me",
                headers=headers,
                timeout=10
            )
            
            if response.status_code != 200:
                logger.error(f"Discord bot authentication failed: {response.status_code}")
                return False
            
            bot_info = response.json()
            logger.info(f"Discord bot authenticated as: {bot_info.get('username')}#{bot_info.get('discriminator')}")
            
            # Test channel access
            response = requests.get(
                f"{self.base_url}/channels/{self.channel_id}",
                headers=headers,
                timeout=10
            )
            
            if response.status_code != 200:
                logger.error(f"Cannot access Discord channel {self.channel_id}: {response.status_code}")
                return False
            
            channel_info = response.json()
            logger.info(f"Discord channel accessible: {channel_info.get('name')} (ID: {self.channel_id})")
            
            return True
            
        except Exception as e:
            logger.error(f"Error testing Discord connection: {e}")
            return False
