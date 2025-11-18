"""
Discord Username Service

Service for fetching and updating Discord usernames for TTCreator records.
"""
import os
import requests
from django.conf import settings
from core.logger import logger
from tiktok.models import TTCreator


class DiscordUsernameService:
    """Service for managing Discord usernames in TTCreator records."""
    
    def __init__(self):
        self.discord_token = os.getenv('DISCORD_TOKEN')
        self.base_url = "https://discord.com/api/v10"
        
        if not self.discord_token:
            logger.warning("DISCORD_TOKEN not found in environment variables")
    
    def get_discord_username(self, discord_id: str) -> str:
        """
        Get Discord username from Discord user ID using Discord API.
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            Discord username or fallback string
        """
        if not self.discord_token:
            logger.warning("Cannot fetch Discord username: DISCORD_TOKEN not configured")
            return f"User-{discord_id}"
        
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
    
    def update_creator_discord_username(self, creator: TTCreator) -> bool:
        """
        Update a single creator's Discord username.
        
        Args:
            creator: TTCreator instance
            
        Returns:
            bool: True if updated successfully, False otherwise
        """
        try:
            if not creator.discord_id or not creator.discord_id.discord_id:
                logger.warning(f"Creator {creator.id} has no Discord ID")
                return False
            
            discord_id = creator.discord_id.discord_id
            username = self.get_discord_username(discord_id)
            
            # Only update if username changed
            if creator.discord_username != username:
                creator.discord_username = username
                creator.save(update_fields=['discord_username', 'updated_at'])
                logger.info(f"Updated Discord username for creator {creator.id}: {username}")
                return True
            else:
                logger.debug(f"Discord username unchanged for creator {creator.id}: {username}")
                return False
                
        except Exception as e:
            logger.error(f"Error updating Discord username for creator {creator.id}: {e}")
            return False
    
    def update_all_creators_discord_usernames(self) -> dict:
        """
        Update Discord usernames for all creators.
        
        Returns:
            dict: Summary of update results
        """
        logger.info("Starting bulk Discord username update for all creators")
        
        creators = TTCreator.objects.select_related('discord_id').all()
        total_creators = creators.count()
        updated_count = 0
        error_count = 0
        skipped_count = 0
        
        for creator in creators:
            try:
                if self.update_creator_discord_username(creator):
                    updated_count += 1
                else:
                    skipped_count += 1
            except Exception as e:
                logger.error(f"Error processing creator {creator.id}: {e}")
                error_count += 1
        
        results = {
            'total_creators': total_creators,
            'updated_count': updated_count,
            'skipped_count': skipped_count,
            'error_count': error_count
        }
        
        logger.info(f"Discord username update completed: {results}")
        return results
    
    def update_creator_discord_username_by_discord_id(self, discord_id: str) -> bool:
        """
        Update Discord username for a creator by Discord ID.
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            bool: True if updated successfully, False otherwise
        """
        try:
            creator = TTCreator.objects.select_related('discord_id').get(
                discord_id__discord_id=discord_id
            )
            return self.update_creator_discord_username(creator)
        except TTCreator.DoesNotExist:
            logger.warning(f"No creator found with Discord ID: {discord_id}")
            return False
        except Exception as e:
            logger.error(f"Error updating Discord username for Discord ID {discord_id}: {e}")
            return False
