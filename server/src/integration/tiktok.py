from typing import Any, Dict, Optional, List
import json
import requests
from django.conf import settings
from tiktok.mixins.tiktok import TikTokAuthMixin
from requests.exceptions import RequestException

from core.logger import logger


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

    def add_product_to_showcase(
        self, data: List[str], discord_id: str
    ) -> Dict[str, Any]:
        """
        Add products to a TikTok showcase.

        Args:
            data: List of products links to be added to the showcase.
            discord_id: The Discord ID of the user.

        Returns:
            Dict containing the API response

        Raises:
            ValueError: If required fields are missing
            RequestException: If the API request fails
        """
        showcase_products_url = (
            f"{self.BASE_URL}affiliate_creator/202405/showcases/products/add"
        )
        self.user = discord_id

        payload = {
            "add_type": "PRODUCT_LINK",
            "product_link": data,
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

    def get_the_showcase_products(self, discord_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetch the showcase products for a TikTok creator.

        Args:
            discord_id: The Discord ID of the user.

        Returns:
            List containing the showcase products or None if not found.
        """
        try:
            products = []
            self.user = discord_id
            next_page_token = None
            showcase_products_url = (
                f"{self.BASE_URL}affiliate_creator/202405/showcases/products"
            )
            while True:
                additional_params = {"page_size": 20, "origin": "SHOWCASE"}
                if next_page_token:
                    additional_params["page_token"] = next_page_token

                signed_url = self.get_signed_url(
                    showcase_products_url, additional_params=additional_params
                )
                response = self._make_request(
                    method="get",
                    url=signed_url,
                    headers=self.base_headers,
                    timeout=30,
                )
                response.raise_for_status()
                response_data = response.json().get("data", {})
                page_products = response_data.get("products", [])
                products.extend(page_products)
                next_page_token = response_data.get("next_page_token", None)
                if not next_page_token:
                    break

            return products

        except RequestException as e:
            raise RequestException(f"Failed to fetch showcase products: {str(e)}")

    def remove_the_showcase_product(
        self, discord_id: str, product_ids: list
    ) -> Dict[str, Any]:
        """
        Remove a product from the TikTok showcase.

        Args:
            discord_id: The Discord ID of the user.
            product_id: The ID of the product to remove.

        Returns:
            Dict containing the API response.
        """
        try:
            self.user = discord_id
            remove_url = f"{self.BASE_URL}affiliate_creator/202409/showcases/products"
            payload = {
                "product_ids": product_ids,
            }
            payload = json.dumps(payload, separators=(",", ":"))
            signed_url = self.get_signed_url(remove_url, payload)

            response = self._make_request(
                method="DELETE",
                url=signed_url,
                headers=self.base_headers,
                timeout=30,
                data=payload,
            )
            response.raise_for_status()
            return response.json()

        except RequestException as e:
            raise RequestException(f"Failed to remove showcase product: {str(e)}")

    def get_creator_profile(self, discord_id: str) -> object:
        try:
            self.user = discord_id
            get_profile_url = f"{self.BASE_URL}affiliate_creator/202405/profiles"
            signed_url = self.get_signed_url(get_profile_url)
            response = self._make_request(
                method="get",
                url=signed_url,
                headers=self.base_headers,
                timeout=30,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise RequestException(f"Failed to get creator performance: {str(e)}")


class SellerAPI(TikTokAuthMixin):
    """API client for TikTok Seller operations."""

    BASE_URL = settings.API_BASE_URL

    def get_authorized_shops(self, access_token: str) -> Dict[str, Any]:
        """
        Fetch authorized shops for the TikTok Seller.

        Args:
            access_token: The access token for the TikTok Seller.

        Returns:
            Dict containing the authorized shops.
        """
        try:
            shops_url = (
                "https://open-api.tiktokglobalshop.com/authorization/202309/shops"
            )
            headers = {
                "x-tts-access-token": access_token,
                "Content-Type": "application/json",
            }
            signed_url = self.get_signed_url(
                shops_url, shop=True, shop_access_token=access_token, auth=True
            )
            response = self._make_request(
                method="get",
                url=signed_url,
                headers=headers,
                timeout=30,
            )
            response.raise_for_status()
            return response.json()
        except RequestException as e:
            raise RequestException(f"Failed to fetch authorized shops: {str(e)}")

    def get_creator_marketplace_performance(self, discord_id: str) -> object:
        try:
            self.user = discord_id
            marketplace_creator_url = f"{self.BASE_URL}affiliate_seller/202505/marketplace_creators/{self.creator_auth_info.creator_user_id}"
            signed_url = self.get_signed_url(marketplace_creator_url, shop=True)
            headers = {
                "x-tts-access-token": self.seller_auth_info.access_token,
                "Content-Type": "application/json",
            }
            response = self._make_request(
                method="get",
                url=signed_url,
                headers=headers,
                timeout=30,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise RequestException(f"Failed to get creator performance: {str(e)}")

    def search_sample_applications(self, discord_id: str) -> object:
        try:

            self.user = discord_id
            sample_application_url = (
                f"{self.BASE_URL}affiliate_seller/202409/sample_applications/search"
            )
            sample_requests = []
            next_page_token = None
            while True:
                additional_params = {"page_size": 50}
                if next_page_token:
                    additional_params["page_token"] = next_page_token
                signed_url = self.get_signed_url(
                    base_url=sample_application_url,
                    additional_params=additional_params,
                    shop=True,
                )
                headers = {
                    "x-tts-access-token": self.seller_auth_info.access_token,
                    "Content-Type": "application/json",
                }
                response = self._make_request(
                    method="post",
                    url=signed_url,
                    headers=headers,
                    timeout=30,
                )
                logger.info("Successfully fetched sample applications.")
                logger.debug(f"Sample applications response: {response.json()}")
                response.raise_for_status()
                response_data = response.json().get("data", {})
                next_page_token = response_data.get("next_page_token", None)
                sample_requests.extend(response_data.get("sample_applications", []))
                if not next_page_token:
                    break
            return sample_requests
        except Exception as e:
            raise RequestException(f"Failed to search sample applications: {str(e)}")
