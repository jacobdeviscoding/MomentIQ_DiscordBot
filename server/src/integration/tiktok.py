from typing import Any, Dict, Optional
import json
import requests
from django.conf import settings
from tiktok.mixins.tiktok import TikTokAuthMixin
from requests.exceptions import RequestException


class TikTokCreatorAPI:
    BASE_URL = settings.BASE_URL
    AUTH_URL = settings.AUTH_URL
    TOKEN_URL = settings.TOKEN_URL
    APP_SECRET = settings.APP_SECRET
    APP_KEY = settings.APP_KEY
    TIKTOK_REFRESH_URL = settings.TIKTOK_REFRESH_URL

    def exchange_code_for_token(self, code):
        params = {
            "app_key": self.APP_KEY,
            "app_secret": self.APP_SECRET,
            "auth_code": code,
            "grant_type": "authorized_code",
        }
        response = requests.get(self.TOKEN_URL, params=params)
        return response.json()


class CreatorAPI(TikTokAuthMixin):
    """API client for TikTok Products operations."""

    BASE_URL = settings.API_BASE_URL

    def add_product_to_showcase(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Add products to a TikTok showcase.

        Args:
            data: Dictionary containing:
                - discord_id: User's Discord ID
                - add_type: Type of addition
                - product_ids: List of product IDs to showcase
                - product_link: Link to the product

        Returns:
            Dict containing the API response

        Raises:
            ValueError: If required fields are missing
            RequestException: If the API request fails
        """
        showcase_products_url = (
            f"{self.BASE_URL}affiliate_creator/202405/showcases/products/add"
        )
        self.user = data.get("discord_id")

        payload = {
            "add_type": data.get("add_type"),
            "product_link": data.get("product_links"),
        }
        payload = json.dumps(payload, separators=(",", ":"))

        try:
            signed_url = self.get_signed_url(showcase_products_url, payload)
            resp = self._make_request(
                method="post",
                url=signed_url,
                headers=self.base_headers,
                timeout=30,
                data=payload,
            )

            resp.raise_for_status()
            result = resp.json()
            return result

        except RequestException as e:
            raise RequestException(f"Failed to showcase product: {str(e)}")

    def get_creator_stats(self, discord_id):
        try:
            seller_search_creator_on_marketplace = (
                f"{self.BASE_URL}/affiliate_seller/202505/marketplace_creators/search"
            )

            self.user = discord_id
            payload = {
                "keyword": self.creator_auth_info.username,
                "page_size": 1,
            }
            # additional_params = settings.SHOP_CIPHER  #TODO: include shop ciher
            signed_url = self.get_signed_url(
                seller_search_creator_on_marketplace, payload
            )
            resp = self.get_signed_url(
                signed_url,
                payload,  # TODO: Add additional params
            )
            resp.raise_for_status()
            result = resp.json()
            return result
        except Exception as e:
            raise RequestException(f"Failed to search creator stats: {str(e)}")
