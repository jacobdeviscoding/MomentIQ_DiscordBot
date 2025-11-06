"""
Enhanced Discord Service with Message ID Tracking

This enhanced version stores Discord message IDs so you can delete messages later.
"""

import os
import requests
import logging
from typing import Dict, Any, List, Optional
from datetime import date, datetime

logger = logging.getLogger(__name__)

class EnhancedDiscordNotificationService:
    """Enhanced Discord service that tracks message IDs for deletion."""
    
    def __init__(self):
        self.discord_token = os.getenv('DISCORD_TOKEN')
        self.channel_id = os.getenv('CHANNEL_ID')
        self.base_url = "https://discord.com/api/v10"

        # Validate required environment variables
        if not self.discord_token:
            raise ValueError("DISCORD_TOKEN environment variable is required")
        if not self.channel_id:
            raise ValueError("CHANNEL_ID environment variable is required")
    
    def send_showcase_update_notification(self, showcase_update: 'ShowcaseUpdate') -> Dict[str, Any]:
        """
        Send Discord notification and return message info including message ID.
        
        Returns:
            Dict with 'success', 'message_id', and 'message_url' keys
        """
        try:
            # Get creator info
            creator_username = showcase_update.creator if showcase_update.creator else None
            if not creator_username:
                creator_username = self.get_discord_username(showcase_update.discord_id)

            user_display = f"{creator_username}"
            old_commission_pct = showcase_update.old_commission_rate / 100.0
            new_commission_pct = showcase_update.new_commission_rate / 100.0
            improvement_pct = showcase_update.commission_improvement / 100.0

            embed = {
                "title": f"🎉 Showcase Updated • {user_display}",
                "description": f"**{showcase_update.product_name}** • {showcase_update.shop_name}\n📊 **{old_commission_pct:.2f}%** → **{new_commission_pct:.2f}%** (+{improvement_pct:.2f}%)",
                "color": 0x00ff00,  # Green color
                "fields": [
                    {
                        "name": "🕐 Updated",
                        "value": f"<t:{int(showcase_update.replacement_completed_at.timestamp())}:R>",
                        "inline": True
                    }
                ]
            }

            # Add main image as thumbnail if available
            if showcase_update.main_image:
                embed["thumbnail"] = {
                    "url": showcase_update.main_image
                }

            # Send message and get response with message ID
            response_data = self._send_embed_to_channel_with_response(embed)
            
            if response_data['success']:
                return {
                    'success': True,
                    'message_id': response_data['message_id'],
                    'message_url': f"https://discord.com/channels/{self.channel_id}/{response_data['message_id']}",
                    'showcase_update_id': showcase_update.id
                }
            else:
                return {'success': False, 'error': response_data.get('error')}
            
        except Exception as e:
            logger.error(f"Error sending showcase update notification: {e}")
            return {'success': False, 'error': str(e)}
    
    def delete_message(self, message_id: str) -> bool:
        """
        Delete a Discord message by its ID.
        
        Args:
            message_id: Discord message ID to delete
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        try:
            headers = {
                'Authorization': f'Bot {self.discord_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.delete(
                f"{self.base_url}/channels/{self.channel_id}/messages/{message_id}",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 204:  # 204 No Content = success
                logger.info(f"Successfully deleted Discord message {message_id}")
                return True
            else:
                logger.error(f"Failed to delete Discord message {message_id}: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting Discord message {message_id}: {e}")
            return False
    
    def delete_messages_from_date(self, target_date: date) -> Dict[str, Any]:
        """
        Delete all messages from a specific date.
        Note: This requires message IDs to be stored in database.
        
        Args:
            target_date: Date to delete messages from
            
        Returns:
            Dict with deletion results
        """
        try:
            # This would require a new model to store message IDs
            # For now, return instructions for manual deletion
            return {
                'success': False,
                'message': 'Message ID tracking not implemented yet. Use manual deletion.',
                'instructions': [
                    f"1. Go to Discord channel: https://discord.com/channels/{self.channel_id}",
                    f"2. Look for messages from {target_date}",
                    f"3. Right-click each message → Delete Message",
                    f"4. Or use Discord's search: 'from:YourBotName after:{target_date} before:{target_date + 1}'"
                ]
            }
            
        except Exception as e:
            logger.error(f"Error in delete_messages_from_date: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_recent_messages(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get recent messages from the Discord channel.
        
        Args:
            limit: Number of messages to retrieve (max 100)
            
        Returns:
            List of message data dictionaries
        """
        try:
            headers = {
                'Authorization': f'Bot {self.discord_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(
                f"{self.base_url}/channels/{self.channel_id}/messages?limit={min(limit, 100)}",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                messages = response.json()
                return [
                    {
                        'id': msg['id'],
                        'content': msg.get('content', ''),
                        'embeds': msg.get('embeds', []),
                        'timestamp': msg['timestamp'],
                        'author': msg['author']
                    }
                    for msg in messages
                ]
            else:
                logger.error(f"Failed to get messages: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting recent messages: {e}")
            return []
    
    def delete_bot_messages_from_today(self) -> Dict[str, Any]:
        """
        Delete all bot messages from today by fetching recent messages and filtering.
        
        Returns:
            Dict with deletion results
        """
        try:
            # Get recent messages
            messages = self.get_recent_messages(100)
            
            if not messages:
                return {'success': False, 'message': 'Could not retrieve messages'}
            
            # Filter for today's bot messages
            today = date.today()
            bot_messages_today = []
            
            for msg in messages:
                # Parse timestamp
                msg_timestamp = datetime.fromisoformat(msg['timestamp'].replace('Z', '+00:00'))
                msg_date = msg_timestamp.date()
                
                # Check if it's from today and from a bot (or has embeds indicating it's a showcase update)
                if (msg_date == today and 
                    (msg['author'].get('bot', False) or 
                     any('Showcase Updated' in embed.get('title', '') for embed in msg.get('embeds', [])))):
                    bot_messages_today.append(msg)
            
            # Delete the messages
            deleted_count = 0
            failed_count = 0
            
            for msg in bot_messages_today:
                if self.delete_message(msg['id']):
                    deleted_count += 1
                else:
                    failed_count += 1
            
            return {
                'success': True,
                'deleted_count': deleted_count,
                'failed_count': failed_count,
                'total_found': len(bot_messages_today)
            }
            
        except Exception as e:
            logger.error(f"Error deleting bot messages from today: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_discord_username(self, discord_id: str) -> str:
        """Get Discord username from Discord user ID."""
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
                
                if discriminator == '0':
                    return f"@{username}"
                else:
                    return f"{username}#{discriminator}"
            else:
                return f"User-{discord_id}"
                
        except Exception as e:
            logger.error(f"Error getting Discord username for {discord_id}: {e}")
            return f"User-{discord_id}"
    
    def _send_embed_to_channel_with_response(self, embed: Dict[str, Any]) -> Dict[str, Any]:
        """
        Send embed message to Discord channel and return full response.
        
        Returns:
            Dict with 'success', 'message_id', and other response data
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
                response_data = response.json()
                return {
                    'success': True,
                    'message_id': response_data['id'],
                    'channel_id': response_data['channel_id'],
                    'timestamp': response_data['timestamp']
                }
            else:
                return {
                    'success': False,
                    'error': f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
