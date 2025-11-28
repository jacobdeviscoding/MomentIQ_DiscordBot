"""
Discord notification service for TikTok showcase product updates.
Sends notifications when showcase products are replaced with higher commission rates.
"""

import os
import requests
import time
import asyncio
from collections import defaultdict, deque
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from core.logger import logger
from django.conf import settings
import json
import traceback


class DiscordNotificationService:
    """Service for sending Discord notifications about showcase product updates with rate limiting."""

    def __init__(self):
        self.discord_token = os.getenv('DISCORD_TOKEN')
        self.channel_id = os.getenv('CHANNEL_ID')
        self.base_url = "https://discord.com/api/v10"

        # Rate limiting configuration
        self.rate_limit_per_user = 5  # Max 5 DMs per user per hour
        self.rate_limit_global = 50   # Max 50 DMs total per minute
        self.delay_between_dms = 2    # 2 seconds between each DM

        # Rate limiting tracking
        self.user_message_times = defaultdict(deque)  # Track message times per user
        self.global_message_times = deque()           # Track global message times
        self.message_queue = []                       # Queue for pending messages

        # Logging configuration
        self.detailed_logging = True  # Enable detailed logging
        self.log_embeds = True       # Log embed content

        # Statistics tracking
        self.stats = {
            'total_attempts': 0,
            'successful_sends': 0,
            'queued_messages': 0,
            'failed_sends': 0,
            'rate_limit_hits': 0,
            'dm_channel_creations': 0,
            'dm_channel_failures': 0
        }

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

    def _can_send_to_user(self, discord_id: str) -> bool:
        """
        Check if we can send a message to a user without hitting rate limits.

        Args:
            discord_id: Discord user ID

        Returns:
            bool: True if we can send, False if rate limited
        """
        now = datetime.now()
        hour_ago = now - timedelta(hours=1)

        # Clean old timestamps for this user
        user_times = self.user_message_times[discord_id]
        while user_times and user_times[0] < hour_ago:
            user_times.popleft()

        # Check if user has exceeded their hourly limit
        if len(user_times) >= self.rate_limit_per_user:
            logger.warning(f"Rate limit exceeded for user {discord_id}: {len(user_times)} messages in last hour")
            return False

        return True

    def _can_send_globally(self) -> bool:
        """
        Check if we can send a message globally without hitting rate limits.

        Returns:
            bool: True if we can send, False if rate limited
        """
        now = datetime.now()
        minute_ago = now - timedelta(minutes=1)

        # Clean old timestamps
        while self.global_message_times and self.global_message_times[0] < minute_ago:
            self.global_message_times.popleft()

        # Check if we've exceeded global limit
        if len(self.global_message_times) >= self.rate_limit_global:
            logger.warning(f"Global rate limit exceeded: {len(self.global_message_times)} messages in last minute")
            return False

        return True

    def _record_message_sent(self, discord_id: str):
        """
        Record that a message was sent to track rate limits.

        Args:
            discord_id: Discord user ID
        """
        now = datetime.now()
        self.user_message_times[discord_id].append(now)
        self.global_message_times.append(now)

    def _wait_for_rate_limit(self):
        """
        Wait for the appropriate delay between messages to avoid spam detection.
        """
        time.sleep(self.delay_between_dms)

    def _log_dm_attempt(self, discord_id: str, embed: Dict[str, Any], action: str, details: str = "",
                        creator: str = None, showcase_update=None, triggered_by: str = None, batch_id: str = None):
        """
        Log detailed information about DM attempts.

        Args:
            discord_id: Discord user ID
            embed: The embed being sent
            action: Action taken (SENT, QUEUED, FAILED, etc.)
            details: Additional details
            creator: Creator username (optional)
            showcase_update: Related ShowcaseUpdate instance (optional)
            triggered_by: What triggered this DM (optional)
            batch_id: Batch ID for grouping (optional)
        """
        log_data = {
            'timestamp': datetime.now().isoformat(),
            'discord_id': discord_id,
            'action': action,
            'embed_title': embed.get('title', 'No title'),
            'embed_description_length': len(embed.get('description', '')),
            'has_thumbnail': 'thumbnail' in embed,
            'field_count': len(embed.get('fields', [])),
            'details': details,
            'queue_size': len(self.message_queue),
            'stats': self.stats.copy()
        }

        if self.log_embeds and action in ['SENT', 'FAILED']:
            log_data['embed_content'] = embed

        logger.info(f"DISCORD_DM_{action}: {json.dumps(log_data, indent=2)}")

        # Also write to dedicated Discord DM log file
        self._write_to_dm_log_file(action, log_data)

        # Save to database for persistent logging
        self._save_dm_log_to_db(
            discord_id=discord_id,
            embed=embed,
            action=action,
            details=details,
            creator=creator,
            showcase_update=showcase_update,
            triggered_by=triggered_by,
            batch_id=batch_id
        )

    def _write_to_dm_log_file(self, action: str, log_data: Dict[str, Any]):
        """Write Discord DM log entry to dedicated log file."""
        try:
            # Create logs directory if it doesn't exist
            log_dir = "logs"
            if not os.path.exists(log_dir):
                os.makedirs(log_dir)

            log_file = os.path.join(log_dir, "discord_dm.log")

            # Format log entry
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]  # Include milliseconds
            log_entry = f"{timestamp}|INFO|discord_dm:{action.lower()}:1 - DISCORD_DM_{action}: {json.dumps(log_data)}\n"

            # Append to log file
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry)

        except Exception as e:
            # Don't let logging errors break the main functionality
            logger.error(f"Failed to write to Discord DM log file: {e}")

    def _save_dm_log_to_db(self, discord_id: str, embed: Dict[str, Any], action: str,
                           details: str = "", creator: str = None, showcase_update=None,
                           triggered_by: str = None, batch_id: str = None):
        """
        Save DM log entry to database for persistent tracking.

        Args:
            discord_id: Discord user ID
            embed: The embed being sent
            action: Action taken (SENT, QUEUED, FAILED, etc.)
            details: Additional details (used as error message for failures)
            creator: Creator username (optional)
            showcase_update: Related ShowcaseUpdate instance (optional)
            triggered_by: What triggered this DM (optional)
            batch_id: Batch ID for grouping (optional)
        """
        try:
            from tiktok.models import DMLog

            # Map action to status
            status_map = {
                'SENT': 'SENT',
                'QUEUED': 'QUEUED',
                'FAILED': 'FAILED',
                'EXCEPTION': 'FAILED',
                'RATE_LIMITED': 'RATE_LIMITED',
                'DM_CHANNEL_FAILED': 'FAILED',
                'DM_CHANNEL_CREATED': None,  # Don't log channel creation as separate entry
                'PROCESSED': 'PROCESSED',
            }

            status = status_map.get(action)
            if status is None:
                return  # Skip logging for non-status actions

            # Determine DM type from embed title
            dm_type = 'OTHER'
            embed_title = embed.get('title', '')
            if 'Showcase' in embed_title or 'showcase' in embed_title:
                dm_type = 'SHOWCASE_UPDATE'
            elif 'Sample' in embed_title or 'sample' in embed_title:
                dm_type = 'SAMPLE_APPLICATION'
            elif 'Test' in embed_title or 'test' in embed_title:
                dm_type = 'MANUAL'

            # Set error message for failed attempts
            error_message = details if action in ['FAILED', 'EXCEPTION', 'DM_CHANNEL_FAILED'] else None

            DMLog.log_dm_attempt(
                discord_id=discord_id,
                embed=embed,
                status=status,
                dm_type=dm_type,
                creator=creator,
                showcase_update=showcase_update,
                error_message=error_message,
                triggered_by=triggered_by,
                batch_id=batch_id
            )

        except Exception as e:
            # Don't let database logging errors break the main functionality
            logger.error(f"Failed to save DM log to database: {e}")

    def _update_stats(self, action: str):
        """Update internal statistics."""
        self.stats['total_attempts'] += 1

        if action == 'SENT':
            self.stats['successful_sends'] += 1
        elif action == 'QUEUED':
            self.stats['queued_messages'] += 1
        elif action == 'FAILED':
            self.stats['failed_sends'] += 1
        elif action == 'RATE_LIMITED':
            self.stats['rate_limit_hits'] += 1

    def get_detailed_stats(self) -> Dict[str, Any]:
        """Get detailed statistics about Discord DM operations."""
        return {
            'stats': self.stats.copy(),
            'current_queue_size': len(self.message_queue),
            'rate_limits': {
                'per_user_limit': self.rate_limit_per_user,
                'global_limit': self.rate_limit_global,
                'delay_between_dms': self.delay_between_dms
            },
            'queued_messages': [
                {
                    'discord_id': msg['discord_id'],
                    'timestamp': msg['timestamp'].isoformat(),
                    'embed_title': msg['embed'].get('title', 'No title')
                }
                for msg in self.message_queue
            ]
        }

    def send_dm_to_user(self, discord_id: str, embed: Dict[str, Any],
                        creator: str = None, showcase_update=None,
                        triggered_by: str = None, batch_id: str = None) -> bool:
        """
        Send a direct message to a specific Discord user with rate limiting.

        Args:
            discord_id: Discord user ID
            embed: Discord embed dictionary
            creator: Creator username for logging (optional)
            showcase_update: Related ShowcaseUpdate instance for logging (optional)
            triggered_by: What triggered this DM for logging (optional)
            batch_id: Batch ID for grouping related DMs (optional)

        Returns:
            bool: True if sent successfully, False otherwise
        """
        # Store logging context for use in _log_dm_attempt calls
        log_context = {
            'creator': creator,
            'showcase_update': showcase_update,
            'triggered_by': triggered_by,
            'batch_id': batch_id
        }

        try:
            self._update_stats('ATTEMPT')

            # Check rate limits
            if not self._can_send_to_user(discord_id) or not self._can_send_globally():
                self._update_stats('RATE_LIMITED')
                self._log_dm_attempt(discord_id, embed, 'RATE_LIMITED',
                                   f"User limit: {len(self.user_message_times[discord_id])}/{self.rate_limit_per_user}, "
                                   f"Global limit: {len(self.global_message_times)}/{self.rate_limit_global}",
                                   **log_context)

                self.message_queue.append({
                    'discord_id': discord_id,
                    'embed': embed,
                    'timestamp': datetime.now(),
                    'log_context': log_context
                })

                self._update_stats('QUEUED')
                self._log_dm_attempt(discord_id, embed, 'QUEUED', f"Added to queue, position: {len(self.message_queue)}",
                                   **log_context)
                return False

            # Create DM channel first
            headers = {
                'Authorization': f'Bot {self.discord_token}',
                'Content-Type': 'application/json'
            }

            # Create DM channel
            dm_payload = {
                "recipient_id": discord_id
            }

            dm_response = requests.post(
                f"{self.base_url}/users/@me/channels",
                headers=headers,
                json=dm_payload,
                timeout=10
            )

            if dm_response.status_code != 200:
                self.stats['dm_channel_failures'] += 1
                error_details = f"Status: {dm_response.status_code}, Response: {dm_response.text[:200]}"
                self._log_dm_attempt(discord_id, embed, 'DM_CHANNEL_FAILED', error_details, **log_context)
                return False

            self.stats['dm_channel_creations'] += 1
            dm_channel = dm_response.json()
            dm_channel_id = dm_channel['id']
            self._log_dm_attempt(discord_id, embed, 'DM_CHANNEL_CREATED', f"Channel ID: {dm_channel_id}", **log_context)

            # Wait to avoid spam detection
            self._wait_for_rate_limit()

            # Send message to DM channel
            message_payload = {
                "embeds": [embed]
            }

            message_response = requests.post(
                f"{self.base_url}/channels/{dm_channel_id}/messages",
                headers=headers,
                json=message_payload,
                timeout=10
            )

            if message_response.status_code == 200:
                self._record_message_sent(discord_id)
                self._update_stats('SENT')

                message_data = message_response.json()
                success_details = f"Message ID: {message_data.get('id', 'unknown')}, Channel: {dm_channel_id}"
                self._log_dm_attempt(discord_id, embed, 'SENT', success_details, **log_context)
                return True
            else:
                self._update_stats('FAILED')
                error_details = f"Status: {message_response.status_code}, Response: {message_response.text[:200]}"
                self._log_dm_attempt(discord_id, embed, 'FAILED', error_details, **log_context)
                return False

        except Exception as e:
            self._update_stats('FAILED')
            error_details = f"Exception: {str(e)}, Traceback: {traceback.format_exc()[:500]}"
            self._log_dm_attempt(discord_id, embed, 'EXCEPTION', error_details, **log_context)
            return False

    def send_showcase_updates_to_users(self, updates_by_user: Dict[str, List[Dict[str, Any]]]) -> Dict[str, int]:
        """
        Send showcase update notifications to multiple users with proper rate limiting.

        Args:
            updates_by_user: Dictionary mapping discord_id to list of update embeds

        Returns:
            Dict with success/failure counts
        """
        results = {
            'sent': 0,
            'queued': 0,
            'failed': 0
        }

        for discord_id, embeds in updates_by_user.items():
            logger.info(f"Processing {len(embeds)} updates for user {discord_id}")

            for embed in embeds:
                try:
                    success = self.send_dm_to_user(discord_id, embed)
                    if success:
                        results['sent'] += 1
                    else:
                        results['queued'] += 1

                except Exception as e:
                    logger.error(f"Failed to send update to user {discord_id}: {e}")
                    results['failed'] += 1

        logger.info(f"Batch send results: {results}")
        return results

    def process_queued_messages(self) -> int:
        """
        Process messages that were queued due to rate limiting.

        Returns:
            int: Number of messages successfully sent from queue
        """
        sent_count = 0
        remaining_queue = []

        for queued_msg in self.message_queue:
            discord_id = queued_msg['discord_id']
            embed = queued_msg['embed']
            log_context = queued_msg.get('log_context', {})

            # Check if message is too old (older than 1 hour)
            if datetime.now() - queued_msg['timestamp'] > timedelta(hours=1):
                logger.warning(f"Dropping old queued message for user {discord_id}")
                continue

            # Try to send the message with log context
            if self.send_dm_to_user(discord_id, embed, **log_context):
                sent_count += 1
            else:
                # Still can't send, keep in queue
                remaining_queue.append(queued_msg)

        # Update queue with remaining messages
        self.message_queue = remaining_queue

        if sent_count > 0:
            logger.info(f"Processed {sent_count} queued messages, {len(self.message_queue)} remaining")

        return sent_count
    
    def send_showcase_update_notification(self, showcase_update: 'ShowcaseUpdate') -> bool:
        """
        Send Discord notification for successful showcase product replacement.
        
        Args:
            showcase_update: ShowcaseUpdate instance with replacement details
            
        Returns:
            bool: True if notification sent successfully, False otherwise
        """
        try:
            # showcase_update.creator is already a string (the creator username)
            creator_username = showcase_update.creator if showcase_update.creator else None

            # Fallback to Discord username if creator username not available
            if not creator_username:
                creator_username = self.get_discord_username(showcase_update.discord_id)

            # Calculate commission rates as percentages
            old_commission_pct = showcase_update.old_commission_rate / 100
            new_commission_pct = showcase_update.new_commission_rate / 100
            improvement_pct = showcase_update.commission_improvement / 100

            # Create compact embed message with thumbnail
            # Show creator username instead of Discord ID
            user_display = creator_username if creator_username else showcase_update.discord_id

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

            # Add affiliate link as a field (truncated for security)
            # if showcase_update.affiliate_link:
            #     link_preview = showcase_update.affiliate_link[:50] + "..." if len(showcase_update.affiliate_link) > 50 else showcase_update.affiliate_link
            #     embed["fields"].append({
            #         "name": "🔗 Affiliate Link",
            #         "value": f"`{link_preview}`",
            #         "inline": False
            #     })
            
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
                    # Use Discord mention format to make username clickable
                    user_mention = f"<@{update.discord_id}>" if update.discord_id else discord_username
                    old_pct = update.old_commission_rate / 100
                    new_pct = update.new_commission_rate / 100
                    improvement_pct = update.commission_improvement / 100

                    update_details.append(
                        f"• {user_mention}: {old_pct:.2f}% → {new_pct:.2f}% (+{improvement_pct:.2f}%)"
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
