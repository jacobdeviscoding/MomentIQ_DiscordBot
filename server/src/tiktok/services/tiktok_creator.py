from typing import Optional, Tuple
import requests
from django.db import transaction
from tiktok.models import TTCreator, SellerAuthInfo, PartnerAuthInfo
from core.logger import logger
from core.utils.date_utils import (
    unix_timestamp_to_datetime,
    get_date_days_from_now,
    unix_to_datetime,
)
from rest_framework.exceptions import ValidationError
from django.conf import settings
from core.models import User


class TikTokAccessTokenRefreshService:
    def _refresh_access_token_if_needed(self, user_credentials):
        logger.info(f"🔄 Refreshing access token")
        refresh_response = self._refresh_access_token(user_credentials)
        if refresh_response.get("error"):
            logger.error(f"❌ Failed to refresh token for shop: {refresh_response}")
            raise Exception(f"Failed to refresh token for shop: {refresh_response}")

        data = refresh_response.get("data")
        if not data:
            logger.error(f"❌ No data in refresh response: {refresh_response}")
            raise Exception(f"Token refresh failed - no data in response: {refresh_response}")

        user_credentials.access_token = data.get("access_token")
        user_credentials.refresh_token = data.get("refresh_token")
        user_credentials.access_expiry_time = unix_to_datetime(
            data.get("access_token_expire_in")
        )
        user_credentials.refresh_expiry_time = unix_to_datetime(
            data.get("refresh_token_expire_in")
        )
        user_credentials.save()
        logger.info(f"✅ Successfully refreshed access token for shop")

        return user_credentials

    def _refresh_access_token(self, refresh_token):
        params = {
            "app_key": settings.APP_KEY,
            "app_secret": settings.APP_SECRET,
            "refresh_token": refresh_token.refresh_token,
            "grant_type": "refresh_token",
        }
        response = requests.get(settings.TIKTOK_REFRESH_URL, params=params)
        return response.json()


class CreatorAuthService(TikTokAccessTokenRefreshService):

    @transaction.atomic
    def update_or_create_auth_info(
        self, token_response: dict[str:str], user: User, state: str
    ) -> None:
        """
        Update or create TTCreator authentication information based on token response.
        Only updates access_token, refresh_token and their expiry times.

        Args:
            token_response (dict): Response containing authentication tokens
            user (User): User associated with the creator

        Returns:
            TTCreator: Updated or created TTCreator object
        """
        from integration.tiktok import CreatorAPI

        if "access_token" not in token_response.get("data", {}):
            logger.error("No access token found in token response")
            raise ValueError("Invalid token response: Missing access token")

        data = token_response.get("data")
        logger.info("Token response data fetched")

        access_token = data.get("access_token")
        refresh_token = data.get("refresh_token")
        access_expiry = unix_timestamp_to_datetime(data.get("access_token_expire_in"))
        refresh_expiry = unix_timestamp_to_datetime(data.get("refresh_token_expire_in"))
        open_id = data.get("open_id")  # TikTok Open ID from token exchange

        # Get creator profile using the access token directly (not from database)
        creator_api = CreatorAPI()
        creator_profile = creator_api.get_creator_profile_with_token(access_token)
        creator_user_id = creator_profile.get("data").get("creator_user_id")
        creator_user_name = creator_profile.get("data").get("username")

        # Get user basic info (display_name) from TikTok Display API
        user_info = creator_api.get_user_basic_info(access_token)
        display_name = user_info.get("data", {}).get("user", {}).get("display_name")

        logger.info(f"Auth data - Open ID: {open_id}, Creator User ID: {creator_user_id}, Display Name: {display_name}")

        # Get Discord username
        from tiktok.services.discord_username import DiscordUsernameService
        discord_service = DiscordUsernameService()
        discord_username = discord_service.get_discord_username(user.discord_id)

        # Check if this TikTok account already exists (might be from code-based auth with pending user)
        existing_creator = TTCreator.objects.filter(creator_user_id=creator_user_id).first()
        if existing_creator:
            old_user = existing_creator.discord_id
            # Update the existing creator to link to the real user
            existing_creator.discord_id = user
            existing_creator.access_token = access_token
            existing_creator.refresh_token = refresh_token
            existing_creator.access_expiry_time = access_expiry
            existing_creator.refresh_expiry_time = refresh_expiry
            existing_creator.username = creator_user_name
            existing_creator.discord_username = discord_username
            existing_creator.open_id = open_id  # Save TikTok Open ID
            existing_creator.display_name = display_name  # Save TikTok display name
            existing_creator.save()

            # Clean up temporary pending user if it was a code-based auth
            if old_user and old_user.id != user.id and old_user.discord_id.startswith("pending_"):
                logger.info(f"Cleaning up temporary user: {old_user.discord_id}")
                old_user.delete()

            logger.info(f"Updated existing creator (from code-based auth) - Username: {creator_user_name}, Display Name: {display_name}, Open ID: {open_id}, now linked to Discord ID: {user.discord_id}")
            return existing_creator

        # Use update_or_create to atomically update or create the record
        creator, created = TTCreator.objects.update_or_create(
            discord_id=user,
            defaults={
                "access_token": access_token,
                "refresh_token": refresh_token,
                "access_expiry_time": access_expiry,
                "refresh_expiry_time": refresh_expiry,
                "creator_user_id": creator_user_id,
                "username": creator_user_name,
                "discord_username": discord_username,
                "open_id": open_id,  # Save TikTok Open ID
                "display_name": display_name,  # Save TikTok display name
            },
        )

        logger.info(f"{'Created' if created else 'Updated'} creator info - Username: {creator_user_name}, Creator User ID: {creator_user_id}, Discord ID: {user.discord_id}")
        if created:
            logger.info(f"Created new creator with auth tokens: {creator}")
        else:
            logger.info(f"Updated auth tokens for creator {creator}")
        return creator

    @transaction.atomic
    def create_auth_info_without_user(self, token_response: dict) -> TTCreator:
        """
        Create TTCreator authentication info without linking to a User.
        Used for code-based auth where user links their Discord later.

        Args:
            token_response (dict): Response containing authentication tokens

        Returns:
            TTCreator: Created TTCreator object (without discord_id)
        """
        from integration.tiktok import CreatorAPI

        if "access_token" not in token_response.get("data", {}):
            logger.error("No access token found in token response")
            raise ValueError("Invalid token response: Missing access token")

        data = token_response.get("data")
        logger.info("Token response data fetched for code-based auth")

        access_token = data.get("access_token")
        refresh_token = data.get("refresh_token")
        access_expiry = unix_timestamp_to_datetime(data.get("access_token_expire_in"))
        refresh_expiry = unix_timestamp_to_datetime(data.get("refresh_token_expire_in"))
        open_id = data.get("open_id")  # TikTok Open ID from token exchange

        # Get creator profile using the access token directly
        creator_api = CreatorAPI()
        creator_profile = creator_api.get_creator_profile_with_token(access_token)
        creator_user_id = creator_profile.get("data").get("creator_user_id")
        creator_user_name = creator_profile.get("data").get("username")

        # Get user basic info (display_name) from TikTok Display API
        user_info = creator_api.get_user_basic_info(access_token)
        display_name = user_info.get("data", {}).get("user", {}).get("display_name")

        logger.info(f"Code-based auth data - Open ID: {open_id}, Creator User ID: {creator_user_id}, Display Name: {display_name}")

        # Check if this TikTok account is already linked
        existing_creator = TTCreator.objects.filter(creator_user_id=creator_user_id).first()
        if existing_creator:
            # Update the existing creator's tokens
            existing_creator.access_token = access_token
            existing_creator.refresh_token = refresh_token
            existing_creator.access_expiry_time = access_expiry
            existing_creator.refresh_expiry_time = refresh_expiry
            existing_creator.username = creator_user_name
            existing_creator.open_id = open_id  # Save TikTok Open ID
            existing_creator.display_name = display_name  # Save TikTok display name
            existing_creator.save()
            logger.info(f"Updated existing creator tokens: {creator_user_name}, Display Name: {display_name}, Open ID: {open_id}")
            return existing_creator

        # Create a temporary user to satisfy the foreign key (will be replaced on /link)
        temp_discord_id = f"pending_{creator_user_id}"
        temp_user, _ = User.objects.get_or_create(
            discord_id=temp_discord_id,
            defaults={"is_active": False}
        )

        # Create new creator
        creator = TTCreator.objects.create(
            discord_id=temp_user,
            access_token=access_token,
            refresh_token=refresh_token,
            access_expiry_time=access_expiry,
            refresh_expiry_time=refresh_expiry,
            creator_user_id=creator_user_id,
            username=creator_user_name,
            open_id=open_id,  # Save TikTok Open ID
            display_name=display_name,  # Save TikTok display name
        )

        logger.info(f"Created new creator without user link: {creator_user_name}, Display Name: {display_name}, Creator User ID: {creator_user_id}, Open ID: {open_id}")
        return creator

    def get_creator_info_by_discord_id(self, discord_id: str) -> dict:
        """
        Get creator information including username, discord_id, and creator_user_id.

        Args:
            discord_id: Discord ID of the user

        Returns:
            Dict containing creator information
        """
        try:
            user = User.objects.get(discord_id=discord_id)
            creator = user.tiktok_creator
            return {
                "username": creator.username,
                "discord_id": discord_id,
                "creator_user_id": creator.creator_user_id,
                "access_token": creator.access_token,
                "created_at": creator.created_at,
                "updated_at": creator.updated_at
            }
        except (User.DoesNotExist, TTCreator.DoesNotExist):
            return None

    def get_creator_auth_info(self, user):
        """
        Fetch the shop authorization information for the given user from the database.
        """
        try:
            user = User.objects.get(discord_id=user)
            creator_info = user.tiktok_creator
        except User.DoesNotExist:
            raise ValueError("User with this discord_id does not exist")
        except TTCreator.DoesNotExist:
            raise ValueError("User exists but has no associated TTCreator")
        after_2_days = get_date_days_from_now(2)
        if creator_info.access_expiry_time < after_2_days:
            return self._refresh_access_token_if_needed(creator_info)
        return creator_info


class SellerAuthService(TikTokAccessTokenRefreshService):

    def update_or_create_seller_auth_info(
        self,
        token_response: dict[str:str],
    ) -> None:
        """
        Update or create SellerAuthInfo authentication information based on token response.
        Only updates access_token, refresh_token and their expiry times.

        Args:
            token_response (dict): Response containing authentication tokens
            user (User): User associated with the seller

        Returns:
            SellerAuthInfo: Updated or created SellerAuthInfo object
        """
        from integration.tiktok import SellerAPI

        # Log the full token response for debugging
        logger.info(f"Token exchange response: {token_response}")

        # Check if token exchange was successful
        if not token_response:
            raise ValueError("Token response is None or empty")

        # Check for TikTok API error response
        if "code" in token_response and token_response.get("code") != 0:
            error_msg = token_response.get("message", "Unknown TikTok API error")
            logger.error(f"TikTok API error: {error_msg}")
            raise ValueError(f"TikTok API error: {error_msg}")

        data = token_response.get("data")
        if not data:
            logger.error(f"No 'data' key in token response: {token_response}")
            raise ValueError("Token response does not contain 'data' key")

        access_token = data.get("access_token")
        refresh_token = data.get("refresh_token")
        access_expiry = unix_timestamp_to_datetime(data.get("access_token_expire_in"))
        refresh_expiry = unix_timestamp_to_datetime(data.get("refresh_token_expire_in"))

        if not access_token:
            logger.error(f"No access_token in response data: {data}")
            raise ValueError("No access_token found in response")

        shop_response = SellerAPI().get_authorized_shops(access_token)
        shop_data = shop_response.get("data", {}).get("shops", [{}])[0]

        # Use update_or_create to atomically update or create the record
        seller_auth_info, created = SellerAuthInfo.objects.update_or_create(
            defaults={
                "access_token": access_token,
                "refresh_token": refresh_token,
                "access_expiry_time": access_expiry,
                "refresh_expiry_time": refresh_expiry,
                "shop_id": shop_data.get("id"),
                "shop_name": shop_data.get("name"),
                "shop_cipher": shop_data.get("cipher"),
            },
        )
        if created:
            logger.info(f"Created new seller auth info: {seller_auth_info}")
        else:
            logger.info(f"Updated seller auth info: {seller_auth_info}")
        return seller_auth_info

    def get_authorized_shops(self, access_token):
        """
        Make a GET request to the TikTok API to retrieve authorized shops.
        Raises exceptions for different error cases.
        """
        headers = {
            "Content-Type": "application/json",
            "x-tts-access-token": access_token,
        }

        try:
            ...

        except Exception as e:
            raise ValidationError(f"Unexpected error: {str(e)}")

    def get_seller_auth_info(self):
        """
        Fetch the shop authorization information for the given user from the database.
        """
        try:
            seller_auth_info = SellerAuthInfo.objects.first()
        except SellerAuthInfo.DoesNotExist:
            raise ValueError("User with this discord_id does not exist")
        except SellerAuthInfo.DoesNotExist:
            raise ValueError("User exists but has no associated TTCreator")
        after_2_days = get_date_days_from_now(2)
        if seller_auth_info.access_expiry_time < after_2_days:
            return self._refresh_access_token_if_needed(seller_auth_info)
        return seller_auth_info


class PartnerAuthService(TikTokAccessTokenRefreshService):
    """Service for managing TikTok Partner authentication."""

    def update_or_create_partner_auth_info(
        self,
        token_response: dict[str:str],
        discord_id: str = None
    ) -> PartnerAuthInfo:
        """
        Update or create PartnerAuthInfo authentication information based on token response.

        For partner authentication, we don't call the shop API since partner tokens
        are different from seller tokens and may not have access to shop endpoints.

        Args:
            token_response (dict): Response containing authentication tokens
            discord_id (str): Discord ID of the user (optional)

        Returns:
            PartnerAuthInfo: Updated or created PartnerAuthInfo object
        """
        try:
            data = token_response.get("data")
            access_token = data.get("access_token")
            refresh_token = data.get("refresh_token")
            access_expiry = unix_timestamp_to_datetime(data.get("access_token_expire_in"))
            refresh_expiry = unix_timestamp_to_datetime(data.get("refresh_token_expire_in"))

            # For partner auth, we use a default shop_id since we don't have shop data
            # Partner tokens are global and not tied to specific shops
            default_shop_id = "partner_global"

            # Use update_or_create to atomically update or create the record
            partner_auth_info, created = PartnerAuthInfo.objects.update_or_create(
                shop_id=default_shop_id,
                defaults={
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "access_expiry_time": access_expiry,
                    "refresh_expiry_time": refresh_expiry,
                    "shop_name": "Partner Global Access",
                    "shop_cipher": None,  # Partner tokens don't have shop ciphers
                },
            )

            if created:
                logger.info(f"Created new partner auth info: {partner_auth_info}")
            else:
                logger.info(f"Updated partner auth info: {partner_auth_info}")

            return partner_auth_info

        except Exception as e:
            logger.error(f"Error creating/updating partner auth info: {str(e)}")
            raise

    def get_partner_auth_info(self, discord_id: str = None) -> PartnerAuthInfo:
        """
        Fetch the partner authorization information from the database.

        Since partner auth is global (not user-specific), we get the first available
        partner auth info regardless of discord_id.

        Args:
            discord_id (str): Discord ID (optional, for compatibility)

        Returns:
            PartnerAuthInfo: Partner authentication information
        """
        try:
            # Get the first (and should be only) partner auth info
            # Partner auth is global, not tied to specific users
            partner_auth_info = PartnerAuthInfo.objects.first()
            if not partner_auth_info:
                raise ValueError("No partner authorization found. Please authorize the partner first.")
        except PartnerAuthInfo.DoesNotExist:
            raise ValueError("No partner authorization found. Please authorize the partner first.")

        # Check if token needs refresh
        after_2_days = get_date_days_from_now(2)
        if partner_auth_info.access_expiry_time and partner_auth_info.access_expiry_time < after_2_days:
            return self._refresh_access_token_if_needed(partner_auth_info)
        return partner_auth_info
