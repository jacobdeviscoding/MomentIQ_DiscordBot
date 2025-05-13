from typing import Dict

from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken
from core.logger import logger
from core.utils.date_utils import unix_timestamp_to_datetime
from integration.tiktok import TikTokCreatorAPI


class TikTokAuthService:
    def update_or_create_shop_auth_info(self, token_response, user):
        if "access_token" in token_response["data"]:
            data = token_response.get("data")
            print("token response data fetched")
            access_token = data.get("access_token")
            logger.debug(f"Access token: { access_token}")
            refresh_token = data.get("refresh_token")
            access_expiry = unix_timestamp_to_datetime(
                data.get("access_token_expire_in")
            )
            refresh_expiry = unix_timestamp_to_datetime(
                data.get("refresh_token_expire_in")
            )

            shops_response = TikTokCreatorAPI().get_authorized_shops(access_token)
            if shops_response.get("error"):
                raise ValidationError(
                    {
                        "error": "Failed to get authorized shops",
                        "details": shops_response,
                    }
                )

            shops = shops_response.get("data", {}).get("shops", [])
            for shop in shops:
                shop_id = shop.get("id")
                shop_cipher = shop.get("cipher")
                shop_name = shop.get("name")
                existing_shop = ShopAuthInfo.objects.filter(user=user).first()

                if existing_shop:
                    if existing_shop.shop_id != shop_id:
                        raise ValueError(
                            "You already have an existing shop linked with a different shop ID."
                        )

                # Update or create shop info for the same shop ID
                ShopAuthInfo.objects.update_or_create(
                    user=user,
                    shop_id=shop_id,
                    defaults={
                        "access_token": access_token,
                        "refresh_token": refresh_token,
                        "shop_cipher": shop_cipher,
                        "shop_name": shop_name,
                        "access_expiry_time": access_expiry,
                        "refresh_expiry_time": refresh_expiry,
                        "is_token_expired": False,
                    },
                )

        else:
            raise ValidationError("Access token not found in token response")


    def get_shop_auth_info(self, user):
        """
        Fetch the shop authorization information for the given user from the database.
        """
        try:
            return ShopAuthInfo.objects.get(user=user)
        except ShopAuthInfo.DoesNotExist:
            return None

    def get_user_shop_auth_infos(self, user):
        return ShopAuthInfo.objects.filter(user=user)
