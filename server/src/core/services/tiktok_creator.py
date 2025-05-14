from typing import Optional, Tuple
import requests
from tiktok.models import TTCreator
from core.logger import logger
from core.utils.date_utils import (
    unix_timestamp_to_datetime,
    get_date_days_from_now,
    unix_to_datetime,
)
from django.conf import settings


class CreatorAuthService:

    def update_or_create_auth_info(self, token_response, user):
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
                discord_id=user,
                access_token=access_token,
                refresh_token=refresh_token,
                access_expiry_time=access_expiry,
                refresh_expiry_time=refresh_expiry,
            )

            logger.info(f"Created new creator with auth tokens: {creator}")
            return creator

    def get_creator_auth_info(self, user):
        """
        Fetch the shop authorization information for the given user from the database.
        """
        try:
            creator_info = TTCreator.objects.get(discord_id__discord_id=user)
            after_2_days = get_date_days_from_now(2)
            if creator_info.access_expiry_time < after_2_days:
                return self._refresh_access_token_if_needed(creator_info)

        except TTCreator.DoesNotExist:
            return None

    def _refresh_access_token_if_needed(self, user_credentials):

        refresh_response = self._refresh_access_token(user_credentials)
        if refresh_response.get("error"):
            logger.error(
                f"❌ Failed to refresh token for shop {user_credentials.discord_id}: {refresh_response}"
            )
            raise Exception(
                f"Failed to refresh token for shop {user_credentials.discord_id}: {refresh_response}"
            )

        data = refresh_response.get("data")
        user_credentials.access_token = data.get("access_token")
        user_credentials.refresh_token = data.get("refresh_token")
        user_credentials.access_expiry_time = unix_to_datetime(
            data.get("access_token_expire_in")
        )
        user_credentials.refresh_expiry_time = unix_to_datetime(
            data.get("refresh_token_expire_in")
        )
        user_credentials.save()

        return user_credentials

    def _refresh_access_token(self, refresh_token):
        params = {
            "app_key": settings.APP_KEY,
            "app_secret": settings.APP_SECRET,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
        response = requests.get(self.TIKTOK_REFRESH_URL, params=params)
        return response.json()
