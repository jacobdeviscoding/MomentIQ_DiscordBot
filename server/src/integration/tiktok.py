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

    def _set_user_from_discord_id(self, discord_id: str):
        """Helper method to set self.user from Discord ID and clear auth cache."""
        from core.models import User
        try:
            self.user = User.objects.get(discord_id=discord_id)
            # Clear cached auth info to force refresh for new user
            if hasattr(self, '_creator_auth_info'):
                delattr(self, '_creator_auth_info')
            if hasattr(self, '_seller_auth_info'):
                delattr(self, '_seller_auth_info')
        except User.DoesNotExist:
            raise RequestException(f"User with Discord ID {discord_id} not found")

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
        self._set_user_from_discord_id(discord_id)

        payload = {
            "add_type": "PRODUCT_LINK",
            "product_link": data,
        }
        payload = json.dumps(payload, separators=(",", ":"))

        try:
            signed_url = self.get_signed_url(showcase_products_url, body=payload)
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
            self._set_user_from_discord_id(discord_id)
            next_page_token = None
            page_count = 0
            max_pages = 50  # Safety limit to prevent infinite loops
            seen_tokens = set()  # Track seen tokens to detect loops

            showcase_products_url = (
                f"{self.BASE_URL}affiliate_creator/202405/showcases/products"
            )

            while True:
                page_count += 1

                # Safety check to prevent infinite loops
                if page_count > max_pages:
                    logger.warning(f"Reached maximum page limit ({max_pages}) for showcase products. Breaking loop.")
                    break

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
                response_json = response.json()
                response_data = response_json.get("data", {})
                page_products = response_data.get("products", [])
                products.extend(page_products)
                next_page_token = response_data.get("next_page_token", None)

                logger.debug(f"Page {page_count}: Retrieved {len(page_products)} products, next_page_token: '{next_page_token}'")

                # Debug: Log the full response structure for the first page to understand the format
                if page_count == 1:
                    logger.debug(f"First page response structure: {list(response_json.keys())}")
                    logger.debug(f"Data structure: {list(response_data.keys()) if response_data else 'No data'}")

                # Break if no next_page_token or if it's "0" (TikTok's way of indicating no more pages)
                if not next_page_token or next_page_token == "0":
                    logger.debug(f"Breaking pagination: next_page_token is '{next_page_token}'")
                    break

                # Additional safety: if no products returned, break to avoid infinite loop
                if len(page_products) == 0:
                    logger.warning("No products returned in this page, breaking pagination loop")
                    break

                # Safety check: detect if we've seen this token before (infinite loop detection)
                if next_page_token in seen_tokens:
                    logger.warning(f"Detected repeated next_page_token '{next_page_token}', breaking to prevent infinite loop")
                    break
                seen_tokens.add(next_page_token)

            logger.info(f"Retrieved {len(products)} total showcase products across {page_count} pages")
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
            self._set_user_from_discord_id(discord_id)
            remove_url = f"{self.BASE_URL}affiliate_creator/202409/showcases/products"
            payload = {
                "product_ids": product_ids,
            }
            payload = json.dumps(payload, separators=(",", ":"))
            signed_url = self.get_signed_url(remove_url, body=payload)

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
            self._set_user_from_discord_id(discord_id)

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
        except RequestException:
            raise  # Re-raise RequestException from _set_user_from_discord_id
        except Exception as e:
            raise RequestException(f"Failed to get creator profile: {str(e)}")

    def search_sample_applications(
        self,
        discord_id: str,
        application_statuses: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Search sample applications for a TikTok creator.

        Args:
            discord_id: The Discord ID of the user.
            application_statuses: List of application statuses to filter by (e.g., ["PENDING"])

        Returns:
            Dict containing the API response with sample applications

        Raises:
            RequestException: If the API request fails
        """
        try:
            self._set_user_from_discord_id(discord_id)

            sample_applications_url = (
                f"{self.BASE_URL}affiliate_creator/202412/sample_applications/search"
            )
            sample_applications = []
            next_page_token = None

            # Use "PENDING" and "AWAITING_SHIPMENT" as default if no statuses provided
            if application_statuses is None:
                application_statuses = ["PENDING", "AWAITING_SHIPMENT"]

            while True:
                # Build the request payload
                payload = {"application_statuses": application_statuses}

                # Build additional parameters for URL (pagination goes here)
                additional_params = {"page_size": 50}
                if next_page_token:
                    additional_params["page_token"] = next_page_token

                payload_json = json.dumps(payload, separators=(",", ":"))

                signed_url = self.get_signed_url(
                    base_url=sample_applications_url,
                    body=payload_json,
                    additional_params=additional_params,
                )

                response = self._make_request(
                    method="post",
                    url=signed_url,
                    headers=self.base_headers,
                    data=payload_json,
                    timeout=30,
                )

                response.raise_for_status()
                response_data = response.json().get("data", {})
                next_page_token = response_data.get("next_page_token", None)
                sample_applications.extend(response_data.get("sample_applications", []))
                # Break if no next_page_token or if it's "0" (TikTok's way of indicating no more pages)
                if not next_page_token or next_page_token == "0":
                    break

            # Log only once after all pages are processed
            logger.info("Successfully searched sample applications.")
            logger.debug(f"Total sample applications found: {len(sample_applications)}")

            # Return the full response structure to show all data correctly
            return {
                "sample_applications": sample_applications,
                "total_count": len(sample_applications)
            }

        except Exception as e:
            raise RequestException(f"Failed to search sample applications: {str(e)}")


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
            self._set_user_from_discord_id(discord_id)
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
            self._set_user_from_discord_id(discord_id)
            sample_application_url = (
                f"{self.BASE_URL}affiliate_seller/202409/sample_applications/search"
            )
            sample_requests = []
            next_page_token = None
            while True:
                additional_params = {"page_size": 20}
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
                response.raise_for_status()
                response_data = response.json().get("data", {})
                next_page_token = response_data.get("next_page_token", None)
                sample_requests.extend(response_data.get("sample_applications", []))
                # Break if no next_page_token or if it's "0" (TikTok's way of indicating no more pages)
                if not next_page_token or next_page_token == "0":
                    break

            # Log only once after all pages are processed
            logger.info("Successfully fetched sample applications.")
            logger.debug(f"Total sample applications found: {len(sample_requests)}")
            return sample_requests
        except Exception as e:
            raise RequestException(f"Failed to search sample applications: {str(e)}")

    def search_target_collaborations(
        self,
        discord_id: str,
        creator_accept_status: Optional[str] = None,
        free_sample_setting: Optional[str] = None,
        search_param: Optional[Dict[str, str]] = None,
        creator_user_id: Optional[str] = None,
        collaboration_status: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Search target collaborations for a TikTok seller.

        Args:
            discord_id: The Discord ID of the user.
            creator_accept_status: Creator acceptance status (e.g., "ACCEPT")
            free_sample_setting: Free sample setting (e.g., "WITH_FREE_SAMPLE")
            search_param: Search parameters with keyword_type and keyword
            creator_user_id: Creator user ID to filter by
            collaboration_status: Collaboration status (e.g., "ONGOING")

        Returns:
            Dict containing the API response with target collaborations

        Raises:
            RequestException: If the API request fails
        """
        try:
            self._set_user_from_discord_id(discord_id)
            target_collaborations_url = (
                f"{self.BASE_URL}affiliate_seller/202409/target_collaborations/search"
            )
            target_collaborations = []
            next_page_token = None

            while True:
                # Build the request payload
                payload = {}
                if creator_accept_status:
                    payload["creator_accept_status"] = creator_accept_status
                if free_sample_setting:
                    payload["free_sample_setting"] = free_sample_setting
                if search_param:
                    payload["search_param"] = search_param
                if creator_user_id:
                    payload["creator_user_id"] = creator_user_id
                if collaboration_status:
                    payload["collaboration_status"] = collaboration_status

                # Build additional parameters for URL
                additional_params = {"page_size": 20}
                if next_page_token:
                    additional_params["page_token"] = next_page_token

                payload_json = json.dumps(payload, separators=(",", ":"))

                signed_url = self.get_signed_url(
                    base_url=target_collaborations_url,
                    body=payload_json,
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
                    data=payload_json,
                    timeout=30,
                )

                response.raise_for_status()
                response_data = response.json().get("data", {})
                next_page_token = response_data.get("next_page_token", None)
                target_collaborations.extend(response_data.get("target_collaborations", []))
                # Break if no next_page_token or if it's "0" (TikTok's way of indicating no more pages)
                if not next_page_token or next_page_token == "0":
                    break

            # Log only once after all pages are processed
            logger.info("Successfully searched target collaborations.")
            logger.debug(f"Total target collaborations found: {len(target_collaborations)}")
            return target_collaborations

        except Exception as e:
            raise RequestException(f"Failed to search target collaborations: {str(e)}")

    def search_orders(
        self,
        discord_id: str,
        order_status: Optional[str] = "UNPAID",
        sort_order: Optional[str] = "ASC",
        sort_field: Optional[str] = "create_time",
        shipping_type: Optional[str] = "TIKTOK",
        is_buyer_request_cancel: Optional[bool] = False,
        create_time_ge: Optional[int] = None,
        create_time_lt: Optional[int] = None,
        update_time_ge: Optional[int] = None,
        update_time_lt: Optional[int] = None,
        buyer_user_id: Optional[str] = None,
        warehouse_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Search orders for a TikTok seller.

        Args:
            discord_id: The Discord ID of the user.
            order_status: Order status filter (default: "UNPAID")
            sort_order: Sort order ASC/DESC (default: "ASC")
            sort_field: Field to sort by (default: "create_time")
            shipping_type: Shipping type filter (default: "TIKTOK")
            is_buyer_request_cancel: Filter for buyer cancel requests (default: False)
            create_time_ge: Filter orders created after this timestamp
            create_time_lt: Filter orders created before this timestamp
            update_time_ge: Filter orders updated after this timestamp
            update_time_lt: Filter orders updated before this timestamp
            buyer_user_id: Filter by buyer user ID
            warehouse_ids: List of warehouse IDs to filter by

        Returns:
            Dict containing the API response with orders

        Raises:
            RequestException: If the API request fails
        """
        try:
            self._set_user_from_discord_id(discord_id)
            orders_search_url = f"{self.BASE_URL}order/202309/orders/search"

            search_orders = []
            next_page_token = None

            while True:
                # Build the request payload (without pagination params)
                payload = {
                    "order_status": order_status,
                    "shipping_type": shipping_type,
                    "is_buyer_request_cancel": is_buyer_request_cancel
                }

                # Add optional filters
                if create_time_ge is not None:
                    payload["create_time_ge"] = create_time_ge
                if create_time_lt is not None:
                    payload["create_time_lt"] = create_time_lt
                if update_time_ge is not None:
                    payload["update_time_ge"] = update_time_ge
                if update_time_lt is not None:
                    payload["update_time_lt"] = update_time_lt
                if buyer_user_id:
                    payload["buyer_user_id"] = buyer_user_id
                if warehouse_ids:
                    payload["warehouse_ids"] = warehouse_ids

                # Build additional parameters for URL (pagination and sorting go here)
                additional_params = {
                    "sort_order": sort_order,
                    "sort_field": sort_field,
                    "page_size": 50
                }
                if next_page_token:
                    additional_params["page_token"] = next_page_token

                payload_json = json.dumps(payload, separators=(",", ":"))

                signed_url = self.get_signed_url(
                    base_url=orders_search_url,
                    body=payload_json,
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
                    data=payload_json,
                    timeout=30,
                )

                response.raise_for_status()
                response_data = response.json().get("data", {})
                next_page_token = response_data.get("next_page_token", None)
                search_orders.extend(response_data.get("orders", []))
                # Break if no next_page_token or if it's "0" (TikTok's way of indicating no more pages)
                if not next_page_token or next_page_token == "0":
                    break

            # Log only once after all pages are processed
            logger.info("Successfully searched orders.")
            logger.debug(f"Total orders found: {len(search_orders)}")
            return search_orders

        except Exception as e:
            raise RequestException(f"Failed to search orders: {str(e)}")

    def create_target_collaboration(
        self,
        discord_id: str,
        name: str = "test",
        message: str = "message",
        end_time: str = None,
        products: List[Dict[str, Any]] = None,
        creator_user_ids: List[str] = None,
        seller_contact_info: Optional[Dict[str, str]] = None,
        free_sample_rule: Optional[Dict[str, bool]] = None
    ) -> Dict[str, Any]:
        """
        Create a target collaboration for a TikTok seller.

        Args:
            discord_id: The Discord ID of the user (for authentication only, not in payload).
            name: Name of the target collaboration (default: "test")
            message: Message for the collaboration (default: "message")
            end_time: End time as timestamp string
            products: List of products with id and target_commission_rate
            creator_user_ids: List of creator user IDs to invite
            seller_contact_info: Seller contact information (default email: forrest@bemomentiq.com)
            free_sample_rule: Optional free sample settings

        Returns:
            Dict containing the API response with target collaboration ID

        Raises:
            RequestException: If the API request fails
        """
        try:
            self._set_user_from_discord_id(discord_id)
            create_collaboration_url = (
                f"{self.BASE_URL}affiliate_seller/202405/target_collaborations"
            )

            # Set default seller contact info if not provided
            if seller_contact_info is None:
                seller_contact_info = {"email": "forrest@bemomentiq.com"}

            # Build the request payload (discord_id is NOT included in payload)
            payload = {
                "name": name,
                "message": message,
                "end_time": end_time,
                "products": products or [],
                "creator_user_ids": creator_user_ids or [],
                "seller_contact_info": seller_contact_info
            }

            # Add optional free sample rule
            if free_sample_rule:
                payload["free_sample_rule"] = free_sample_rule

            payload_json = json.dumps(payload, separators=(",", ":"))

            signed_url = self.get_signed_url(
                base_url=create_collaboration_url,
                body=payload_json,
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
                data=payload_json,
                timeout=30,
            )

            logger.info("Successfully created target collaboration.")
            logger.debug(f"Create collaboration response: {response.json()}")
            response.raise_for_status()
            return response.json()

        except Exception as e:
            raise RequestException(f"Failed to create target collaboration: {str(e)}")

    def get_campaigns(
        self,
        discord_id: str,
        page_token: Optional[str] = None,
        campaign_type: str = "MY_CAMPAIGNS",
        query_type_filter: str = "DEFAULT",
        page_size: int = 20,
        status: Optional[str] = None,
        category_asset_cipher: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get campaigns for a TikTok affiliate partner.

        Args:
            discord_id: The Discord ID of the user.
            page_token: Token for pagination
            campaign_type: Type of campaigns (default: "MY_CAMPAIGNS")
            query_type_filter: Query type filter (default: "DEFAULT")
            page_size: Number of campaigns per page (default: 20)
            status: Campaign status filter (e.g., "READY")
            category_asset_cipher: Category asset cipher for filtering

        Returns:
            List containing the campaigns

        Raises:
            RequestException: If the API request fails
        """
        try:
            campaigns = []
            self._set_user_from_discord_id(discord_id)
            next_page_token = page_token
            campaigns_url = f"{self.BASE_URL}affiliate_partner/202405/campaigns"

            while True:
                # Build additional parameters for URL
                additional_params = {
                    "page_size": page_size,
                    "type": campaign_type,
                    "query_type_filter": query_type_filter
                }

                if next_page_token:
                    additional_params["page_token"] = next_page_token
                if status:
                    additional_params["status"] = status
                if category_asset_cipher:
                    additional_params["category_asset_cipher"] = category_asset_cipher

                signed_url = self.get_signed_url(
                    base_url=campaigns_url,
                    additional_params=additional_params,
                    shop=True,
                )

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
                response_data = response.json().get("data", {})
                next_page_token = response_data.get("next_page_token", None)
                campaigns.extend(response_data.get("campaigns", []))
                # Break if no next_page_token or if it's "0" (TikTok's way of indicating no more pages)
                if not next_page_token or next_page_token == "0":
                    break

            # Log only once after all pages are processed
            logger.info("Successfully fetched campaigns.")
            logger.debug(f"Total campaigns found: {len(campaigns)}")
            return campaigns

        except Exception as e:
            raise RequestException(f"Failed to get campaigns: {str(e)}")

    def get_authorized_category_assets(self, discord_id: str) -> Dict[str, Any]:
        """
        Get authorized category assets for a TikTok partner.

        Args:
            discord_id: The Discord ID of the user.

        Returns:
            Dict containing the API response with category assets

        Raises:
            RequestException: If the API request fails
        """
        try:
            self._set_user_from_discord_id(discord_id)
            category_assets_url = f"{self.BASE_URL}authorization/202405/category_assets"

            signed_url = self.get_signed_url(
                base_url=category_assets_url,
                shop=True,
            )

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

            logger.info("Successfully fetched authorized category assets.")
            logger.debug(f"Category assets response: {response.json()}")
            response.raise_for_status()
            return response.json()

        except Exception as e:
            raise RequestException(f"Failed to get authorized category assets: {str(e)}")


class PartnerAPI(TikTokAuthMixin):
    """API client for TikTok Partner operations."""

    BASE_URL = settings.API_BASE_URL

    def get_campaigns(
        self,
        page_token: Optional[str] = None,
        campaign_type: str = "MY_CAMPAIGNS",
        query_type_filter: str = "DEFAULT",
        page_size: int = 20,
        status: Optional[str] = None,
        category_asset_cipher: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get campaigns for a TikTok affiliate partner.

        Args:
            page_token: Token for pagination
            campaign_type: Type of campaigns (default: "MY_CAMPAIGNS")
            query_type_filter: Query type filter (default: "DEFAULT")
            page_size: Number of campaigns per page (default: 20)
            status: Campaign status filter (e.g., "READY")
            category_asset_cipher: Category asset cipher for filtering

        Returns:
            List containing the campaigns

        Raises:
            RequestException: If the API request fails
        """
        try:
            campaigns = []
            next_page_token = page_token
            campaigns_url = f"{self.BASE_URL}affiliate_partner/202405/campaigns"

            while True:
                # Build additional parameters for URL
                additional_params = {
                    "page_size": page_size,
                    "type": campaign_type,
                    "query_type_filter": query_type_filter
                }

                if next_page_token:
                    additional_params["page_token"] = next_page_token
                if status:
                    additional_params["status"] = status
                if category_asset_cipher:
                    additional_params["category_asset_cipher"] = category_asset_cipher

                signed_url = self.get_signed_url(
                    base_url=campaigns_url,
                    additional_params=additional_params,
                    shop=True,
                )

                headers = {
                    "x-tts-access-token": self.partner_auth_info.access_token,
                    "Content-Type": "application/json",
                }

                response = self._make_request(
                    method="get",
                    url=signed_url,
                    headers=headers,
                    timeout=30,
                )

                response.raise_for_status()
                response_data = response.json().get("data", {})
                next_page_token = response_data.get("next_page_token", None)
                campaigns.extend(response_data.get("campaigns", []))
                # Break if no next_page_token or if it's "0" (TikTok's way of indicating no more pages)
                if not next_page_token or next_page_token == "0":
                    break

            # Log only once after all pages are processed
            logger.info("Successfully fetched campaigns.")
            logger.debug(f"Total campaigns found: {len(campaigns)}")
            return campaigns

        except Exception as e:
            raise RequestException(f"Failed to get campaigns: {str(e)}")

    def get_authorized_category_assets(self) -> Dict[str, Any]:
        """
        Get authorized category assets for a TikTok partner.

        Returns:
            Dict containing the API response with category assets

        Raises:
            RequestException: If the API request fails
        """
        try:
            category_assets_url = f"{self.BASE_URL}authorization/202405/category_assets"

            signed_url = self.get_signed_url(
                base_url=category_assets_url,
                shop=True,
            )

            headers = {
                "x-tts-access-token": self.partner_auth_info.access_token,
                "Content-Type": "application/json",
            }

            response = self._make_request(
                method="get",
                url=signed_url,
                headers=headers,
                timeout=30,
            )

            logger.info("Successfully fetched authorized category assets.")
            logger.debug(f"Category assets response: {response.json()}")
            response.raise_for_status()
            return response.json()

        except Exception as e:
            raise RequestException(f"Failed to get authorized category assets: {str(e)}")
