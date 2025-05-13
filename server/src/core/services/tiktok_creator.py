from typing import Optional, Tuple
from tiktok.models import TTCreator, TTCreatorAuth
from core.logger import logger
from core.utils.date_utils import unix_timestamp_to_datetime


class CreatorAuthService:
    def create_creator_auth_code(self, code: str) -> TTCreatorAuth:
        try:
            return TTCreatorAuth.objects.create(
                auth_code=code
            )
        except Exception as e:
            logger.error(f"Failed to create creator auth code: {str(e)}")
            raise
    
    def update_or_create_shop_auth_info(self, token_response, user):
        """
        Update or create TTCreator authentication information based on token response.
        Only updates access_token, refresh_token and their expiry times.
        
        Args:
            token_response (dict): Response containing authentication tokens
            user (User): User associated with the creator
            
        Returns:
            TTCreator: Updated or created TTCreator object
        """
        if "access_token" not in token_response.get("data", {}):
            logger.error("No access token found in token response")
            raise ValueError("Invalid token response: Missing access token")
            
        data = token_response.get("data")
        logger.info("Token response data fetched")
        
        # Extract token data
        access_token = data.get("access_token")
        refresh_token = data.get("refresh_token")
        access_expiry = unix_timestamp_to_datetime(data.get("access_token_expire_in"))
        refresh_expiry = unix_timestamp_to_datetime(data.get("refresh_token_expire_in"))
        
        try:
            creator = TTCreator.objects.get(discord_id=user)
            
            creator.access_token = access_token
            creator.refresh_token = refresh_token
            creator.access_expiry_time = access_expiry
            creator.refresh_expiry_time = refresh_expiry
            creator.save()
            
            logger.info(f"Updated auth tokens for creator {creator}")
            return creator
            
        except TTCreator.DoesNotExist:
            creator = TTCreator.objects.create(
                discord_id = user,
                access_token=access_token,
                refresh_token=refresh_token,
                access_expiry_time=access_expiry,
                refresh_expiry_time=refresh_expiry
            )
            
            logger.info(f"Created new creator with auth tokens: {creator}")
            return creator
