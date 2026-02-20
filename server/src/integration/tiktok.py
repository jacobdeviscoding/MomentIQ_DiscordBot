from typing import Any, Dict, Optional, List, Union
from enum import Enum
import json
import requests
import time
from django.conf import settings
from tiktok.mixins.tiktok import TikTokAuthMixin
from requests.exceptions import RequestException
from tiktok.tables.partner import CategoryAsset

from core.logger import logger


class CampaignStatus(Enum):
    """Enumerated type for TikTok campaign status values."""
    READY = "READY"
    UPCOMING = "UPCOMING"
    ONGOING = "ONGOING"
    CLOSED = "CLOSED"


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

        try:
            response = requests.get(self.TOKEN_URL, params=params, timeout=30)
            response.raise_for_status()  # Raise an exception for bad status codes

            json_response = response.json()

            # Log the response for debugging
            from core.logger import logger
            logger.info(f"Token exchange request URL: {self.TOKEN_URL}")
            logger.info(f"Token exchange params: {params}")
            logger.info(f"Token exchange response: {json_response}")

            return json_response

        except requests.exceptions.RequestException as e:
            from core.logger import logger
            logger.error(f"Token exchange request failed: {str(e)}")
            raise
        except ValueError as e:
            from core.logger import logger
            logger.error(f"Token exchange JSON parsing failed: {str(e)}")
            raise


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
        self, data, discord_id: str
    ) -> Dict[str, Any]:
        """
        Add products to a TikTok showcase.

        Args:
            data: Single product link (str) or list of product links (List[str])
            discord_id: The Discord ID of the user.

        Returns:
            Dict containing results for all products

        Raises:
            ValueError: If required fields are missing
            RequestException: If the API request fails
        """
        showcase_products_url = (
            f"{self.BASE_URL}affiliate_creator/202405/showcases/products/add"
        )
        self._set_user_from_discord_id(discord_id)

        # Handle both single string and list of strings
        if isinstance(data, str):
            product_links = [data]  # Convert single string to list
        else:
            product_links = data  # Already a list

        # TikTok API expects product_link as a single string, not an array
        # We need to add products one by one
        results = {
            "success": [],
            "failed": [],
            "total": len(product_links)
        }

        for product_link in product_links:
            payload = {
                "add_type": "PRODUCT_LINK",
                "product_link": product_link,
            }
            payload_str = json.dumps(payload, separators=(",", ":"))

            try:
                signed_url = self.get_signed_url(showcase_products_url, body=payload_str)
                logger.info(f"📦 Add to showcase: {product_link}")
                resp = self._make_request(
                    method="post",
                    url=signed_url,
                    headers=self.base_headers,
                    timeout=30,
                    data=payload_str,
                )

                resp.raise_for_status()
                result = resp.json()
                results["success"].append({
                    "link": product_link,
                    "response": result
                })
                logger.info(f"✅ Successfully added to showcase: {product_link}")

            except RequestException as e:
                # Try to get the actual error response from TikTok
                error_detail = str(e)
                if hasattr(e, 'response') and e.response is not None:
                    try:
                        error_body = e.response.json()
                        logger.error(f"TikTok add_product_to_showcase error for {product_link}: {error_body}")
                        error_detail = error_body.get("message", str(e))
                    except Exception:
                        logger.error(f"TikTok add_product_to_showcase error (raw): {e.response.text}")

                results["failed"].append({
                    "link": product_link,
                    "error": error_detail
                })

        # If all failed, raise an exception
        if len(results["failed"]) == len(product_links):
            raise RequestException(f"Failed to add all {len(product_links)} products to showcase: {results['failed']}")

        return results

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
            max_pages = 500  # Safety limit to prevent infinite loops (500 pages × 20 = 10,000 products max)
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

                # TikTok showcase products API has a max page_size of 20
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

                # logger.debug(f"Page {page_count}: Retrieved {len(page_products)} products, next_page_token: '{next_page_token}'")

                # Debug: Log the full response structure for the first page to understand the format
                if page_count == 1:
                    logger.debug(f"First page response structure: {list(response_json.keys())}")
                    logger.debug(f"Data structure: {list(response_data.keys()) if response_data else 'No data'}")
                    total_count = response_data.get("total_count", "unknown")
                    logger.info(f"📊 Total showcase products reported by API: {total_count}")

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

    def get_creator_profile_with_token(self, access_token: str) -> object:
        """
        Get creator profile using access token directly (for use during authorization callback).
        This method doesn't require the user to exist in the database yet.
        """
        try:
            get_profile_url = f"{self.BASE_URL}affiliate_creator/202405/profiles"

            # Create headers with the provided access token
            headers = {
                "x-tts-access-token": access_token,
                "Content-Type": "application/json",
            }

            # Create base params for signing
            params = {
                "app_key": settings.APP_KEY,
                "timestamp": self._generate_timestamp(),
            }

            # Use TikTok's signature algorithm (same as _generate_signature method)
            import hashlib
            import hmac
            from urllib.parse import urlencode, urlparse, parse_qs

            # Build query string
            query_string = urlencode(params)
            unsigned_url = f"{get_profile_url}?{query_string}"

            # Generate signature using TikTok's algorithm
            parsed_url = urlparse(unsigned_url)
            query_params = parse_qs(parsed_url.query)

            # Convert query params to single values (parse_qs returns lists)
            query_params = {
                key: value[0]
                for key, value in query_params.items()
                if key not in ["sign", "access_token"]
            }

            # Sort keys and build parameter string
            sorted_keys = sorted(query_params.keys())
            parameter_str = parsed_url.path
            for key in sorted_keys:
                parameter_str += key + query_params[key]

            # Create signature string: app_secret + parameter_str + app_secret
            signature_string = f"{settings.APP_SECRET}{parameter_str}{settings.APP_SECRET}"
            signature = hmac.new(
                settings.APP_SECRET.encode("utf-8"),
                signature_string.encode("utf-8"),
                hashlib.sha256
            ).hexdigest()

            # Build final signed URL
            signed_url = f"{unsigned_url}&sign={signature}"

            response = self._make_request(
                method="get",
                url=signed_url,
                headers=headers,
                timeout=30,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise RequestException(f"Failed to get creator profile with token: {str(e)}")

    def get_user_basic_info(self, access_token: str, fields: list = None) -> dict:
        """
        Get user basic info from TikTok Display API (/v2/user/info/).

        This endpoint returns basic user information like display_name, avatar_url, etc.
        Requires scope: user.info.basic

        Args:
            access_token: User's access token from token exchange
            fields: List of fields to retrieve. Defaults to ['open_id', 'display_name', 'avatar_url']

        Returns:
            dict: User info response with structure:
                {
                    "data": {
                        "user": {
                            "open_id": "...",
                            "display_name": "...",
                            "avatar_url": "..."
                        }
                    },
                    "error": {...}
                }

        Raises:
            RequestException: If the API request fails
        """
        try:
            if fields is None:
                fields = ['open_id', 'display_name', 'avatar_url']

            # TikTok Display API base URL (different from Shop API)
            url = "https://open.tiktokapis.com/v2/user/info/"
            params = {"fields": ",".join(fields)}
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            }

            response = requests.get(url, params=params, headers=headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            from core.logger import logger
            logger.error(f"Failed to get user basic info: {str(e)}")
            # Return empty data instead of raising - display_name is optional
            return {"data": {"user": {}}, "error": {"message": str(e)}}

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

    def search_affiliate_orders(
        self,
        discord_id: str,
        create_time_ge: Optional[int] = None,
        create_time_lt: Optional[int] = None,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Search affiliate orders for a TikTok creator.

        Args:
            discord_id: The Discord ID of the user.
            create_time_ge: Filter orders created on or after this Unix timestamp.
            create_time_lt: Filter orders created before this Unix timestamp.
            status: Filter by order status. Valid values: SETTLED, PENDING, CANCELLED.
                    If not provided, returns all statuses.

        Returns:
            Dict containing the full API response with affiliate orders

        Raises:
            RequestException: If the API request fails
        """
        try:
            self._set_user_from_discord_id(discord_id)

            affiliate_orders_url = (
                f"{self.BASE_URL}affiliate_creator/202410/orders/search"
            )
            orders = []
            next_page_token = None
            last_response_json = None
            api_total_count = 0

            while True:
                # Build the request payload
                payload = {}
                if create_time_ge is not None:
                    payload["create_time_ge"] = create_time_ge
                if create_time_lt is not None:
                    payload["create_time_lt"] = create_time_lt
                if status is not None:
                    payload["status"] = status

                # Build additional parameters for URL (pagination goes here)
                additional_params = {"page_size": 20}
                if next_page_token:
                    additional_params["page_token"] = next_page_token

                payload_json = json.dumps(payload, separators=(",", ":"))

                signed_url = self.get_signed_url(
                    base_url=affiliate_orders_url,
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
                last_response_json = response.json() or {}
                response_data = last_response_json.get("data") or {}

                # Check for API error
                api_code = last_response_json.get("code", 0)
                if api_code != 0:
                    error_message = last_response_json.get("message", "Unknown TikTok API error")
                    logger.error(f"TikTok API error: code={api_code}, message={error_message}")
                    # Return error response instead of raising exception
                    return {
                        "code": api_code,
                        "message": error_message,
                        "request_id": last_response_json.get("request_id", ""),
                        "data": {
                            "orders": [],
                            "total_count": 0
                        }
                    }

                # Get total_count from first response (TikTok returns total across all pages)
                if api_total_count == 0:
                    api_total_count = response_data.get("total_count", 0) or 0

                # Extract orders from response
                page_orders = response_data.get("orders") or []
                orders.extend(page_orders)

                # Check for next page
                next_page_token = response_data.get("next_page_token")
                if not next_page_token:
                    break

                logger.debug(f"Fetching next page with token: {next_page_token}")

            logger.debug(f"Total affiliate orders found: {len(orders)}")

            # Return full response structure matching TikTok API format
            return {
                "code": last_response_json.get("code", 0) if last_response_json else 0,
                "message": last_response_json.get("message", "Success") if last_response_json else "Success",
                "request_id": last_response_json.get("request_id", "") if last_response_json else "",
                "data": {
                    "orders": orders,
                    "total_count": api_total_count if api_total_count > 0 else len(orders)
                }
            }

        except Exception as e:
            raise RequestException(f"Failed to search affiliate orders: {str(e)}")

    def get_open_collaboration_products(
        self,
        discord_id: str,
        product_ids: List[str]
    ) -> Dict[str, Any]:
        """
        Get open collaboration product list by product IDs.

        Args:
            discord_id: The Discord ID of the user.
            product_ids: List of product IDs to fetch (comma-separated in URL).

        Returns:
            Dict containing the full API response with product details

        Raises:
            RequestException: If the API request fails
        """
        try:
            self._set_user_from_discord_id(discord_id)

            open_collab_products_url = (
                f"{self.BASE_URL}affiliate_creator/202509/open_collaborations/products"
            )

            # Build additional parameters for URL (product_ids goes in query params)
            additional_params = {"product_ids": ",".join(product_ids)}

            # Empty body for this API
            payload_json = "{}"

            signed_url = self.get_signed_url(
                base_url=open_collab_products_url,
                body=payload_json,
                additional_params=additional_params,
            )

            logger.debug(
                f"Fetching open collaboration products for creator {discord_id}, "
                f"product_ids: {product_ids}"
            )

            response = self._make_request(
                method="post",
                url=signed_url,
                headers=self.base_headers,
                data=payload_json,
                timeout=30,
            )
            response.raise_for_status()
            response_json = response.json() or {}

            # Check for API error
            api_code = response_json.get("code", 0)
            if api_code != 0:
                error_message = response_json.get("message", "Unknown TikTok API error")
                logger.error(f"TikTok API error: code={api_code}, message={error_message}")
                return {
                    "code": api_code,
                    "message": error_message,
                    "request_id": response_json.get("request_id", ""),
                    "data": {
                        "products": []
                    }
                }

            logger.debug(f"Successfully fetched open collaboration products for creator {discord_id}")

            return response_json

        except Exception as e:
            raise RequestException(f"Failed to get open collaboration products: {str(e)}")

    def get_sample_label(
        self, discord_id: str, product_id: str
    ) -> Dict[str, Any]:
        """
        Get sample application label for a product.

        This API checks if a creator can apply for a free sample of a product.

        API: GET /affiliate_creator/202412/samples/labels

        Args:
            discord_id: The Discord ID of the user.
            product_id: The TikTok product ID to check.

        Returns:
            Dict containing:
                - can_apply: bool - Whether creator can apply for sample
                - status: str - Status of application (TO_APPLY, ONGOING, etc.)
                - application_id: str - If already applied, the application ID
                - reach_limit: bool - Whether creator has reached sample limit
                - sample_product: dict - SKU details if available
                - can_request_sample: bool - Computed field: True if can apply AND not reached limit AND status is TO_APPLY
        """
        logger.info(f"🏷️ Getting sample label for product {product_id}")

        try:
            self._set_user_from_discord_id(discord_id)

            sample_labels_url = f"{self.BASE_URL}affiliate_creator/202412/samples/labels"

            additional_params = {
                "product_id": product_id,
            }

            signed_url = self.get_signed_url(
                sample_labels_url,
                additional_params=additional_params,
            )

            response = self._make_request(
                method="get",
                url=signed_url,
                headers=self.base_headers,
                timeout=30,
            )

            response_data = response.json()

            if response_data.get("code") != 0:
                error_msg = response_data.get("message", "Unknown error")
                logger.warning(f"⚠️ Sample label API error: {error_msg}")
                return {
                    "success": False,
                    "error": error_msg,
                    "code": response_data.get("code"),
                }

            # Extract label data
            label = response_data.get("data", {}).get("label", {})

            can_apply = label.get("can_apply", False)
            reach_limit = label.get("reach_limit", False)
            status = label.get("status", "")
            application_id = label.get("application_id")

            # Compute if creator CAN request sample
            # Conditions: can_apply=True, reach_limit=False, status=TO_APPLY, no application_id
            can_request_sample = (
                can_apply is True and
                reach_limit is False and
                status == "TO_APPLY" and
                (application_id is None or application_id == "")
            )

            result = {
                "success": True,
                "product_id": product_id,
                "can_apply": can_apply,
                "status": status,
                "application_id": application_id,
                "reach_limit": reach_limit,
                "sample_product": label.get("sample_product"),
                "can_request_sample": can_request_sample,
                "raw_response": response_data,
            }

            logger.info(f"✅ Sample label for {product_id}: can_request={can_request_sample}, status={status}")
            return result

        except Exception as e:
            logger.error(f"❌ Failed to get sample label: {str(e)}")
            return {
                "success": False,
                "error": str(e),
            }

    def generate_affiliate_sharing_link(
        self, discord_id: str, product_id: str, campaign_id: str, link_type: str = "TOKO"
    ) -> Dict[str, Any]:
        """
        Generate affiliate sharing link (deep link) for a product.

        API: POST /affiliate_creator/202505/affiliate_sharing_links/general_publishers/generate_batch

        Args:
            discord_id: The Discord ID of the user.
            product_id: The TikTok product ID.
            campaign_id: The campaign ID for the affiliate link.
            link_type: Type of link to generate (TOKO, TIKTOK, etc.). Default: TOKO

        Returns:
            Dict containing:
                - sharing_link: Web link
                - deep_link: Deep link for app
                - one_link: OneLink URL
        """
        logger.info(f"🔗 Generating affiliate sharing link for product {product_id}")

        try:
            self._set_user_from_discord_id(discord_id)

            url = f"{self.BASE_URL}affiliate_creator/202505/affiliate_sharing_links/general_publishers/generate_batch"

            payload = {
                "material": {
                    "ids": [product_id],
                    "type": "PRODUCT"
                },
                "campaign_id": campaign_id,
                "link_type": link_type
            }

            payload_json = json.dumps(payload, separators=(",", ":"))
            signed_url = self.get_signed_url(url, body=payload_json)

            response = self._make_request(
                method="post",
                url=signed_url,
                headers=self.base_headers,
                data=payload_json,
                timeout=30,
            )

            response_data = response.json()

            if response_data.get("code") != 0:
                error_msg = response_data.get("message", "Unknown error")
                logger.warning(f"⚠️ Generate sharing link API error: {error_msg}")
                return {
                    "success": False,
                    "error": error_msg,
                    "code": response_data.get("code"),
                }

            # Extract sharing links
            data = response_data.get("data", {})
            sharing_links = data.get("sharing_links", [])
            failed_materials = data.get("failed_materials", [])

            if failed_materials:
                failed = failed_materials[0]
                logger.warning(f"⚠️ Failed to generate link: {failed.get('fail_reason')}")
                return {
                    "success": False,
                    "error": failed.get("fail_reason", "Unknown error"),
                    "material_id": failed.get("material_id"),
                }

            if sharing_links:
                link_data = sharing_links[0]
                result = {
                    "success": True,
                    "product_id": product_id,
                    "material_id": link_data.get("material_id"),
                    "sharing_link": link_data.get("sharing_link"),
                    "deep_link": link_data.get("deep_link"),
                    "one_link": link_data.get("one_link"),
                    "raw_response": response_data,
                }

                logger.info(f"✅ Generated sharing link for {product_id}")
                return result

            return {
                "success": False,
                "error": "No sharing links returned",
            }

        except Exception as e:
            logger.error(f"❌ Failed to generate sharing link: {str(e)}")
            return {
                "success": False,
                "error": str(e),
            }

    def get_sample_label_with_deep_link(
        self, discord_id: str, product_id: str, campaign_id: str = None, link_type: str = "TOKO"
    ) -> Dict[str, Any]:
        """
        Get sample label AND automatically generate deep link if creator can request sample.

        This combines get_sample_label() and generate_affiliate_sharing_link() into one call.
        If can_request_sample is True and campaign_id is provided, automatically generates deep link.

        Args:
            discord_id: The Discord ID of the user.
            product_id: The TikTok product ID.
            campaign_id: Optional campaign ID for generating deep link.
            link_type: Type of link to generate (TOKO, TIKTOK, etc.). Default: TOKO

        Returns:
            Dict containing sample label data plus deep_link if eligible.
        """
        # First get the sample label
        result = self.get_sample_label(discord_id, product_id)

        if not result.get("success"):
            return result

        # If creator can request sample AND campaign_id provided, generate deep link
        if result.get("can_request_sample") and campaign_id:
            logger.info(f"🎯 Creator can request sample, generating deep link...")

            link_result = self.generate_affiliate_sharing_link(
                discord_id=discord_id,
                product_id=product_id,
                campaign_id=campaign_id,
                link_type=link_type
            )

            if link_result.get("success"):
                result["sharing_link"] = link_result.get("sharing_link")
                result["deep_link"] = link_result.get("deep_link")
                result["one_link"] = link_result.get("one_link")
                result["link_generated"] = True
            else:
                result["link_generated"] = False
                result["link_error"] = link_result.get("error")
        else:
            result["link_generated"] = False
            if not result.get("can_request_sample"):
                result["link_error"] = "Creator cannot request sample"
            elif not campaign_id:
                result["link_error"] = "No campaign_id provided"

        return result


class SellerAPI(TikTokAuthMixin):
    """API client for TikTok Seller operations."""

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

    def get_product_performance(
        self,
        product_id: str,
        start_date: str,
        end_date: str,
        granularity: str = "ALL",
        currency: str = "LOCAL"
    ) -> Dict[str, Any]:
        """
        Get performance data for a specific product using Seller auth.

        API: GET /analytics/202509/shop_products/{product_id}/performance

        Args:
            product_id: TikTok product ID
            start_date: Start date in YYYY-MM-DD format (inclusive)
            end_date: End date in YYYY-MM-DD format (exclusive)
            granularity: Data granularity (ALL, DAY, WEEK, MONTH)
            currency: Currency type (LOCAL, USD)

        Returns:
            Dict containing performance data with GMV
        """
        logger.info(f"📊 Getting performance for product {product_id} ({start_date} to {end_date})")

        try:
            # Build URL
            url = f"{self.BASE_URL}analytics/202509/shop_products/{product_id}/performance"

            # Build additional params
            additional_params = {
                "start_date_ge": start_date,
                "end_date_lt": end_date,
                "granularity": granularity,
                "currency": currency,
            }

            # Use get_signed_url with shop=True to use seller auth
            signed_url = self.get_signed_url(
                base_url=url,
                additional_params=additional_params,
                shop=True,
            )

            headers = {
                "x-tts-access-token": self.seller_auth_info.access_token,
                "content-type": "application/json",
            }

            response = self._make_request(
                method="get",
                url=signed_url,
                headers=headers,
                timeout=30,
            )

            response_data = response.json()

            if response_data.get("code") != 0:
                error_msg = response_data.get("message", "Unknown error")
                logger.warning(f"⚠️ Product performance API error: {error_msg}")
                return None

            # Extract GMV from response
            performance = response_data.get("data", {}).get("performance", {})
            intervals = performance.get("intervals", [])

            if intervals:
                interval = intervals[0]
                sales = interval.get("sales", {})
                gmv_data = sales.get("gmv", {})

                result = {
                    "product_id": product_id,
                    "start_date": start_date,
                    "end_date": end_date,
                    "gmv_amount": gmv_data.get("amount"),
                    "gmv_currency": gmv_data.get("currency"),
                    "raw_response": response_data
                }

                logger.info(f"✅ Product {product_id}: GMV = {gmv_data.get('currency')} {gmv_data.get('amount')}")
                return result

            logger.warning(f"⚠️ No performance data found for product {product_id}")
            return None

        except Exception as e:
            logger.error(f"❌ Failed to get product performance: {str(e)}")
            return None


class PartnerAPI(TikTokAuthMixin):
    """API client for TikTok Partner operations."""

    BASE_URL = settings.API_BASE_URL

    @property
    def partner_auth_info(self):
        """Override partner_auth_info to handle global partner authentication."""
        if not hasattr(self, "_partner_auth_info"):
            from tiktok.services.tiktok_creator import PartnerAuthService
            auth_info = PartnerAuthService().get_partner_auth_info()
            if not auth_info:
                raise ValueError("No partner authorization information found. Please authorize the partner first.")
            self._partner_auth_info = auth_info
        return self._partner_auth_info

    def _get_base_params(self, shop, access_token, auth):
        """Override to use partner auth info for partner APIs."""
        if auth:
            return {
                "access_token": access_token,
                "app_key": settings.APP_KEY,
                "timestamp": self._generate_timestamp(),
            }
        else:
            # For partner APIs, always use partner access token without shop_cipher
            # Partner tokens don't have shop ciphers, regardless of shop parameter
            return {
                "access_token": self.partner_auth_info.access_token,
                "app_key": settings.APP_KEY,
                "timestamp": self._generate_timestamp(),
            }

    def get_campaigns(
        self,
        campaign_type: str = "MY_CAMPAIGNS",
        query_type_filter: str = "DEFAULT",
        status: Optional[Union[CampaignStatus, str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Get campaigns for a TikTok affiliate partner.

        Args:
            campaign_type: Type of campaigns (default: "MY_CAMPAIGNS")
            query_type_filter: Query type filter (default: "DEFAULT")
            status: Campaign status filter. Can be CampaignStatus enum (READY, UPCOMING, ONGOING, CLOSED) or string (e.g., "UNSPECIFIED" for EXCLUSIVE_TIKTOK_SHOP)

        Returns:
            List containing the campaigns

        Raises:
            RequestException: If the API request fails
        """
        logger.info(f"🚀 Starting get_campaigns: {campaign_type}, status={status}")

        try:
            campaigns = []
            next_page_token = None
            page_count = 0
            campaigns_url = f"{self.BASE_URL}affiliate_partner/202405/campaigns"

            # Validate partner auth info
            try:
                partner_auth = self.partner_auth_info
                if not partner_auth.access_token:
                    raise RequestException("Partner access token is missing")
            except Exception as auth_error:
                logger.error(f"❌ Partner authentication error: {auth_error}")
                raise RequestException(f"Partner authentication error: {str(auth_error)}")

            # Get the specific "Creator matchmaking" cipher for affiliate partner APIs
            from tiktok.services.partner import PartnerService
            partner_service = PartnerService()

            try:
                # Get all category assets and find the "Creator matchmaking" one
                category_assets = partner_service.get_category_assets(None)
                creator_matchmaking_cipher = None

                # Look for Creator matchmaking category by name (preferred method)
                for asset in category_assets:
                    if hasattr(asset, 'category_name') and 'Creator matchmaking' in asset.category_name:
                        creator_matchmaking_cipher = asset.cipher
                        break

                # If not found by name, look for category_id 839312
                if not creator_matchmaking_cipher:
                    for asset in category_assets:
                        if hasattr(asset, 'category_id') and str(asset.category_id) == '839312':
                            creator_matchmaking_cipher = asset.cipher
                            break

                if creator_matchmaking_cipher:
                    category_asset_cipher = creator_matchmaking_cipher
                else:
                    logger.warning("⚠️ Creator matchmaking cipher not found, using fallback")
                    # Fallback to first cipher if specific one not found
                    saved_ciphers = partner_service.get_category_ciphers(None)
                    category_asset_cipher = saved_ciphers[0] if saved_ciphers else None

                    if not category_asset_cipher:
                        logger.error("❌ No category asset ciphers found in database")

            except Exception as cipher_error:
                logger.error(f"❌ Error retrieving category asset cipher: {cipher_error}")
                category_asset_cipher = None

            while True:
                page_count += 1

                # Build additional parameters for URL
                additional_params = {
                    "page_size": 50,
                    "type": campaign_type,
                    "query_type_filter": query_type_filter
                }

                # Add optional parameters if provided
                if status:
                    # Handle both enum and string status values
                    if hasattr(status, 'value'):
                        # CampaignStatus enum
                        additional_params["status"] = status.value
                    else:
                        # String value (e.g., "UNSPECIFIED" for EXCLUSIVE_TIKTOK_SHOP)
                        additional_params["status"] = status

                if category_asset_cipher:
                    # Try both parameter names to see which one works
                    additional_params["category_asset_cipher"] = category_asset_cipher
                    # Also try the affiliate partner cipher parameter name
                    additional_params["affiliate_partner_cipher"] = category_asset_cipher

                if next_page_token:
                    additional_params["page_token"] = next_page_token

                # Partner APIs don't use shop ciphers, so use shop=False
                try:
                    signed_url = self.get_signed_url(
                        base_url=campaigns_url,
                        additional_params=additional_params,
                        shop=False,
                    )
                except Exception as url_error:
                    logger.error(f"❌ Failed to generate signed URL: {url_error}")
                    raise RequestException(f"URL signing error: {str(url_error)}")

                headers = {
                    "x-tts-access-token": self.partner_auth_info.access_token,
                    "Content-Type": "application/json",
                }

                # Retry logic for timeout issues
                max_retries = 3
                retry_count = 0
                response = None

                while retry_count < max_retries:
                    try:
                        # Increase timeout for campaigns API as it can be slow
                        timeout = 60 if retry_count == 0 else 90

                        response = self._make_request(
                            method="get",
                            url=signed_url,
                            headers=headers,
                            timeout=timeout,
                        )

                        # Check HTTP status and handle retryable errors
                        try:
                            response.raise_for_status()
                            break  # Success, exit retry loop
                        except requests.exceptions.HTTPError as http_error:
                            # Check if this is a retryable error (5xx server errors)
                            if response.status_code >= 500 and response.status_code < 600:
                                # Server error - retry
                                retry_count += 1
                                if retry_count < max_retries:
                                    wait_time = retry_count * 3  # 3s, 6s, 9s for server errors
                                    logger.warning(f"🔄 Server error {response.status_code}, retrying in {wait_time}s (attempt {retry_count}/{max_retries})")
                                    logger.warning(f"🔍 Response text: {response.text[:200]}...")
                                    time.sleep(wait_time)
                                    continue
                                else:
                                    logger.error(f"❌ All {max_retries} attempts failed due to server errors")
                                    logger.error(f"🔍 Final response status: {response.status_code}")
                                    logger.error(f"🔍 Final response text: {response.text[:500]}...")
                                    raise RequestException(f"TikTok API server error after {max_retries} attempts: {str(http_error)}")
                            else:
                                # Client error (4xx) - don't retry
                                logger.error(f"❌ HTTP client error: {http_error}")
                                logger.error(f"🔍 Response status: {response.status_code}")
                                logger.error(f"🔍 Response text: {response.text[:500]}...")
                                raise RequestException(f"HTTP client error: {str(http_error)}")

                    except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as timeout_error:
                        retry_count += 1
                        if retry_count < max_retries:
                            wait_time = retry_count * 2  # 2s, 4s, 6s
                            logger.warning(f"⏱️ Request timeout, retrying in {wait_time}s (attempt {retry_count}/{max_retries})")
                            time.sleep(wait_time)
                        else:
                            logger.error(f"❌ All {max_retries} attempts failed due to timeout/connection issues")
                            raise RequestException(f"TikTok API timeout after {max_retries} attempts: {str(timeout_error)}")
                    except RequestException:
                        # Re-raise RequestException as-is (already handled above)
                        raise
                    except Exception as other_error:
                        logger.error(f"❌ Non-retryable error: {other_error}")
                        raise

                # Parse JSON response
                try:
                    json_response = response.json()
                except Exception as json_error:
                    logger.error(f"❌ Failed to parse JSON response: {json_error}")
                    logger.error(f"🔍 Response content type: {response.headers.get('content-type', 'unknown')}")
                    logger.error(f"🔍 Response text (first 1000 chars): {response.text[:1000]}")
                    raise RequestException(f"Invalid JSON response from TikTok API: {json_error}")

                if json_response is None:
                    logger.error("❌ JSON response is None")
                    raise RequestException("TikTok API returned null response")

                # Check for TikTok API error response
                api_code = json_response.get("code")
                api_message = json_response.get("message", "No message provided")

                if api_code is not None and api_code != 0:
                    logger.error(f"❌ TikTok API error - Code: {api_code}, Message: {api_message}")
                    logger.error(f"🔍 Full API response: {json_response}")
                    raise RequestException(f"TikTok API error (code {api_code}): {api_message}")

                response_data = json_response.get("data", {})
                if not response_data:
                    logger.warning(f"⚠️ No 'data' field in response: {json_response}")

                next_page_token = response_data.get("next_page_token", None)
                page_campaigns = response_data.get("campaigns", [])

                campaigns.extend(page_campaigns)

                # Break if no next_page_token or if it's "0" (TikTok's way of indicating no more pages)
                if not next_page_token or next_page_token == "0":
                    break

            # Log final results
            logger.info(f"✅ Successfully fetched {len(campaigns)} campaigns across {page_count} pages")

            return campaigns

        except RequestException:
            # Re-raise RequestException as-is (already logged above)
            raise
        except Exception as e:
            logger.error(f"❌ Unexpected error in get_campaigns: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            raise RequestException(f"Failed to get campaigns: {str(e)}")

    def get_campaign_products(
        self,
        campaign_id: str,
        product_name: Optional[str] = None,
        product_id: Optional[str] = None,
        shop_name: Optional[str] = None,
        category_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get products for a specific TikTok affiliate partner campaign.

        Note: This method automatically filters for APPROVED products only.

        Args:
            campaign_id: The campaign ID to get products for
            product_name: Optional product name filter
            product_id: Optional product ID filter
            shop_name: Optional shop name filter
            category_id: Optional category ID filter

        Returns:
            List containing the APPROVED campaign products

        Raises:
            RequestException: If the API request fails
        """
        logger.info(f"🚀 Starting get_campaign_products for campaign: {campaign_id}")

        try:
            products = []
            next_page_token = None
            page_count = 0
            max_pages = 1000  # Increased limit to handle very large campaigns (up to 50,000 products with 50 per page)
            consecutive_failures = 0
            max_consecutive_failures = 2  # Allow 2 consecutive page failures before giving up
            products_url = f"{self.BASE_URL}affiliate_partner/202405/campaigns/{campaign_id}/products"

            # Validate partner auth info
            try:
                partner_auth = self.partner_auth_info
                if not partner_auth.access_token:
                    raise RequestException("Partner access token is missing")
            except Exception as auth_error:
                logger.error(f"❌ Partner authentication error: {auth_error}")
                raise RequestException(f"Partner authentication error: {str(auth_error)}")

            # Get the specific "Creator matchmaking" cipher for affiliate partner APIs
            from tiktok.services.partner import PartnerService
            partner_service = PartnerService()

            try:
                # Get all category assets and find the "Creator matchmaking" one
                category_assets = partner_service.get_category_assets(None)
                creator_matchmaking_cipher = None

                # Look for Creator matchmaking category by name (preferred method)
                for asset in category_assets:
                    if hasattr(asset, 'category_name') and 'Creator matchmaking' in asset.category_name:
                        creator_matchmaking_cipher = asset.cipher
                        break

                # If not found by name, look for category_id 839312
                if not creator_matchmaking_cipher:
                    for asset in category_assets:
                        if hasattr(asset, 'category_id') and str(asset.category_id) == '839312':
                            creator_matchmaking_cipher = asset.cipher
                            break

                if creator_matchmaking_cipher:
                    category_asset_cipher = creator_matchmaking_cipher
                else:
                    logger.warning("⚠️ Creator matchmaking cipher not found, using fallback")
                    # Fallback to first cipher if specific one not found
                    saved_ciphers = partner_service.get_category_ciphers(None)
                    category_asset_cipher = saved_ciphers[0] if saved_ciphers else None

                    if not category_asset_cipher:
                        logger.error("❌ No category asset ciphers found in database")

            except Exception as cipher_error:
                logger.error(f"❌ Error retrieving category asset cipher: {cipher_error}")
                category_asset_cipher = None

            while True:
                page_count += 1

                # Safety check to prevent excessive pagination
                if page_count > max_pages:
                    logger.warning(f"⚠️ Reached maximum page limit ({max_pages}) for campaign {campaign_id}. Retrieved {len(products)} products so far.")
                    logger.warning(f"💡 This campaign appears to have more than 50,000 products - consider investigating campaign size or implementing streaming approach")
                    break

                # Build additional parameters for URL
                # Use adaptive page size strategy: reduce size if we've had failures
                if consecutive_failures == 0:
                    # No recent failures - use progressive sizing
                    if page_count == 1:
                        page_size = 50  # Conservative first page
                    elif page_count <= 3:
                        page_size = 50  # Standard size for early pages
                    elif page_count <= 6:
                        page_size = 75  # Moderate increase for mid pages
                    else:
                        page_size = 50  # Back to smaller size for later pages (avoid 504s)
                else:
                    # We've had failures - use smaller pages to avoid timeouts
                    page_size = max(20, 50 - (consecutive_failures * 10))  # Reduce size with each failure

                additional_params = {
                    "page_size": page_size
                }

                # Log page strategy for debugging
                if consecutive_failures > 0:
                    logger.info(f"📄 Page {page_count}: Using adaptive page_size={page_size} (failures: {consecutive_failures})")
                elif page_count <= 3:
                    logger.info(f"📄 Page {page_count}: Using page_size={page_size}")
                elif page_count % 5 == 0:  # Log every 5th page for large campaigns
                    logger.info(f"📄 Page {page_count}: Using page_size={page_size} (total products: {len(products)})")

                # Add optional parameters if provided
                if product_name:
                    additional_params["product_name"] = product_name
                if product_id:
                    additional_params["product_id"] = product_id
                if shop_name:
                    additional_params["shop_name"] = shop_name
                if category_id:
                    additional_params["category_id"] = category_id

                if category_asset_cipher:
                    additional_params["category_asset_cipher"] = category_asset_cipher

                if next_page_token:
                    additional_params["page_token"] = next_page_token

                additional_params["review_status"] = "APPROVED"
                
                # Partner APIs don't use shop ciphers, so use shop=False
                try:
                    signed_url = self.get_signed_url(
                        base_url=products_url,
                        additional_params=additional_params,
                        shop=False,
                    )
                except Exception as url_error:
                    logger.error(f"❌ Failed to generate signed URL: {url_error}")
                    raise RequestException(f"URL signing error: {str(url_error)}")

                headers = {
                    "x-tts-access-token": self.partner_auth_info.access_token,
                    "Content-Type": "application/json",
                }

                # Add delay between pages to reduce server load (except for first page)
                if page_count > 1:
                    import time
                    delay_seconds = 2  # 2 second delay between pages
                    if page_count % 10 == 0:  # Log every 10th page
                        logger.info(f"⏱️ Adding {delay_seconds}s delay before page {page_count}")
                    time.sleep(delay_seconds)

                # Make single API request - retry logic is handled by enhanced retry system
                try:
                    # Use adaptive timeout: longer for first few pages, shorter for later pages
                    if page_count <= 3:
                        timeout = 120  # 2 minutes for first few pages
                    elif page_count <= 10:
                        timeout = 90   # 1.5 minutes for middle pages
                    else:
                        timeout = 60   # 1 minute for later pages (fail faster to get partial results)

                    response = self._make_request(
                        method="get",
                        url=signed_url,
                        headers=headers,
                        timeout=timeout,
                    )
                    response.raise_for_status()
                    consecutive_failures = 0  # Reset failure counter on success

                except requests.exceptions.HTTPError as http_error:
                    consecutive_failures += 1
                    logger.error(f"❌ HTTP error on page {page_count}: {http_error}")
                    logger.error(f"🔍 Response status: {response.status_code}")
                    logger.error(f"🔍 Response text: {response.text[:500]}...")

                    # Enhanced 504 timeout handling
                    if response.status_code == 504:
                        if page_count > 1:
                            # We have some products already - accept partial results
                            logger.warning(f"⚠️ Page {page_count} timed out (504), but continuing with {len(products)} products from previous pages")
                            logger.warning(f"🔄 Consecutive failures: {consecutive_failures}/{max_consecutive_failures}")
                            logger.info(f"💡 Campaign {campaign_id} appears to be very large - accepting partial results to avoid complete failure")

                            # Try one more time with smaller page size if we haven't exceeded failure limit
                            if consecutive_failures < max_consecutive_failures and page_size > 20:
                                logger.info(f"🔄 Attempting retry with smaller page size (current: {page_size} -> new: 20)")
                                continue  # Retry with smaller page size
                            else:
                                break  # Exit pagination loop with partial results
                        else:
                            # First page failed - this is more serious
                            logger.error(f"🚫 First page timed out (504) for campaign {campaign_id} - campaign may be too large")
                            raise RequestException(f"First page timeout (504): Campaign {campaign_id} may be too large")
                    else:
                        raise RequestException(f"HTTP error: {str(http_error)}")

                except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as timeout_error:
                    consecutive_failures += 1
                    logger.error(f"❌ Request timeout/connection error on page {page_count}: {timeout_error}")

                    # Enhanced timeout error handling
                    if page_count > 1:
                        # We have some products already - accept partial results
                        logger.warning(f"⚠️ Page {page_count} timed out, but continuing with {len(products)} products from previous pages")
                        logger.warning(f"🔄 Consecutive failures: {consecutive_failures}/{max_consecutive_failures}")
                        logger.info(f"💡 Campaign {campaign_id} appears to be very large - accepting partial results to avoid complete failure")

                        # Try one more time with smaller page size if we haven't exceeded failure limit
                        if consecutive_failures < max_consecutive_failures and page_size > 20:
                            logger.info(f"🔄 Attempting retry with smaller page size (current: {page_size} -> new: 20)")
                            continue  # Retry with smaller page size
                        else:
                            break  # Exit pagination loop with partial results
                    else:
                        # First page failed - this is more serious
                        logger.error(f"🚫 First page timed out for campaign {campaign_id} - campaign may be too large")
                        raise RequestException(f"TikTok API timeout/connection error: {str(timeout_error)}")

                except RequestException:
                    # Re-raise RequestException as-is (already handled above)
                    raise

                except Exception as other_error:
                    logger.error(f"❌ Unexpected error on page {page_count}: {other_error}")
                    raise RequestException(f"Unexpected error: {str(other_error)}")

                # Parse JSON response
                try:
                    json_response = response.json()
                except Exception as json_error:
                    logger.error(f"❌ Failed to parse JSON response: {json_error}")
                    logger.error(f"🔍 Response content type: {response.headers.get('content-type', 'unknown')}")
                    logger.error(f"🔍 Response text (first 1000 chars): {response.text[:1000]}")
                    raise RequestException(f"Invalid JSON response from TikTok API: {json_error}")

                if json_response is None:
                    logger.error("❌ JSON response is None")
                    raise RequestException("TikTok API returned null response")

                # Check for TikTok API error response
                api_code = json_response.get("code")
                api_message = json_response.get("message", "No message provided")
                request_id = json_response.get("request_id", "")

                if api_code is not None and api_code != 0:
                    logger.error(f"❌ TikTok API error - Code: {api_code}, Message: {api_message}, Request ID: {request_id}")
                    logger.error(f"🔍 Full API response: {json_response}")
                    raise RequestException(f"TikTok API error (code {api_code}): {api_message}")

                response_data = json_response.get("data", {})
                if not response_data:
                    logger.warning(f"⚠️ No 'data' field in response: {json_response}")

                next_page_token = response_data.get("next_page_token", None)
                page_products = response_data.get("products", [])

                products.extend(page_products)

                # Store the request_id from the last successful page
                last_request_id = request_id

                # Log pagination progress for large campaigns
                if page_count % 5 == 0 or len(page_products) > 0:
                    logger.info(f"📄 Page {page_count}: +{len(page_products)} products (total: {len(products)}) - Campaign {campaign_id} [Request ID: {request_id}]")

                # Break if no next_page_token or if it's "0" (TikTok's way of indicating no more pages)
                if not next_page_token or next_page_token == "0":
                    logger.info(f"🏁 Pagination complete for campaign {campaign_id} - no more pages [Last Request ID: {last_request_id}]")
                    break

            # Log final results
            if consecutive_failures > 0:
                logger.info(f"⚠️ Partially fetched {len(products)} products for campaign {campaign_id} across {page_count} pages (some pages failed)")
            else:
                logger.info(f"✅ Successfully fetched {len(products)} products for campaign {campaign_id} across {page_count} pages")

            return products

        except RequestException:
            # Re-raise RequestException as-is (already logged above)
            raise
        except Exception as e:
            logger.error(f"❌ Unexpected error in get_campaign_products: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            raise

    def get_campaign_products_with_request_id(
        self,
        campaign_id: str,
        product_name: Optional[str] = None,
        product_id: Optional[str] = None,
        shop_name: Optional[str] = None,
        category_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get products for a specific TikTok affiliate partner campaign with request_id.

        This method is identical to get_campaign_products but returns both products
        and the request_id from the TikTok API response.

        Note: This method automatically filters for APPROVED products only.

        Args:
            campaign_id: The campaign ID to get products for
            product_name: Optional product name filter
            product_id: Optional product ID filter
            shop_name: Optional shop name filter
            category_id: Optional category ID filter

        Returns:
            Dict containing:
            - products: List of APPROVED campaign products
            - request_id: TikTok API request ID from the last successful page
            - total_pages: Number of pages processed
        """
        try:
            products = []
            next_page_token = None
            page_count = 0
            max_pages = 1000  # Increased limit to handle very large campaigns (up to 50,000 products with 50 per page)
            consecutive_failures = 0
            max_consecutive_failures = 2  # Allow 2 consecutive page failures before giving up
            products_url = f"{self.BASE_URL}affiliate_partner/202405/campaigns/{campaign_id}/products"
            last_request_id = ""

            # Validate partner auth info
            try:
                partner_auth = self.partner_auth_info
                if not partner_auth.access_token:
                    raise RequestException("Partner access token is missing")
            except Exception as auth_error:
                logger.error(f"❌ Partner authentication error: {auth_error}")
                raise RequestException(f"Partner authentication error: {str(auth_error)}")

            # Get category asset cipher from the partner service (not from partner_auth)
            from tiktok.services.partner import PartnerService
            partner_service = PartnerService()
            category_assets = partner_service.get_category_assets()

            if not category_assets:
                logger.error("❌ No category assets found. Please fetch category assets first.")
                raise RequestException("No category assets found. Please fetch category assets first.")

            # Use the first category asset cipher for "Creator matchmaking"
            creator_matchmaking_cipher = None
            for asset in category_assets:
                if hasattr(asset, 'category_name') and 'Creator matchmaking' in asset.category_name:
                    creator_matchmaking_cipher = asset.cipher
                    break

            # If not found by name, look for category_id 839312
            if not creator_matchmaking_cipher:
                for asset in category_assets:
                    if hasattr(asset, 'category_id') and str(asset.category_id) == '839312':
                        creator_matchmaking_cipher = asset.cipher
                        break

            # Fallback to first cipher if specific one not found
            if not creator_matchmaking_cipher and category_assets:
                creator_matchmaking_cipher = category_assets[0].cipher
                logger.warning("⚠️ Creator matchmaking cipher not found, using first available cipher")

            if not creator_matchmaking_cipher:
                logger.error("❌ No category asset ciphers found")
                raise RequestException("No category asset ciphers found")

            logger.info(f"🔍 Fetching products for campaign {campaign_id} with request_id tracking")

            while page_count < max_pages:
                page_count += 1

                # Build query parameters
                additional_params = {
                    "page_size": 50,
                    "category_asset_cipher": creator_matchmaking_cipher,
                }

                if next_page_token:
                    additional_params["page_token"] = next_page_token

                # Add optional filters
                if product_name:
                    additional_params["product_name"] = product_name
                if product_id:
                    additional_params["product_id"] = product_id
                if shop_name:
                    additional_params["shop_name"] = shop_name
                if category_id:
                    additional_params["category_id"] = category_id

                # Always force APPROVED products only for all APIs
                additional_params["review_status"] = "APPROVED"

                try:
                    # Add delay between pages to reduce server load (except for first page)
                    if page_count > 1:
                        import time
                        delay_seconds = 3  # 3 second delay between pages
                        logger.info(f"⏱️ Adding {delay_seconds}s delay before page {page_count}")
                        time.sleep(delay_seconds)

                    # Generate signed URL
                    signed_url = self.get_signed_url(
                        base_url=products_url,
                        additional_params=additional_params,
                        shop=False,  # Partner APIs don't use shop ciphers
                    )

                    headers = {
                        "x-tts-access-token": partner_auth.access_token,
                        "Content-Type": "application/json",
                    }

                    # Make the request
                    response = self._make_request(
                        method="get",
                        url=signed_url,
                        headers=headers,
                        timeout=120  # Longer timeout for campaign products
                    )
                    response.raise_for_status()

                except requests.exceptions.HTTPError as http_error:
                    status_code = http_error.response.status_code if http_error.response else None

                    # Try to extract request_id from error response
                    try:
                        if http_error.response and http_error.response.content:
                            error_json = http_error.response.json()
                            error_request_id = error_json.get("request_id", "")
                            if error_request_id and not last_request_id:
                                last_request_id = error_request_id
                                logger.info(f"🆔 Captured request_id from error response: {error_request_id}")
                    except:
                        pass  # Ignore JSON parsing errors

                    if status_code == 504:
                        consecutive_failures += 1
                        logger.error(f"❌ HTTP error on page {page_count}: {http_error}")

                        if consecutive_failures >= max_consecutive_failures:
                            logger.warning(f"⚠️ Page {page_count} timed out (504), stopping after {consecutive_failures} consecutive failures")
                            # Return partial results if we have any products
                            if products:
                                logger.info(f"🔄 Returning {len(products)} products from {page_count-1} successful pages before 504 timeout")
                                return {
                                    "products": products,
                                    "request_id": last_request_id,
                                    "total_pages": page_count - 1,
                                    "partial_result": True,
                                    "timeout_reason": "504 Gateway Timeout"
                                }
                            break
                        else:
                            logger.warning(f"⚠️ Page {page_count} timed out (504), but continuing ({consecutive_failures}/{max_consecutive_failures} failures)")
                            continue
                    else:
                        logger.error(f"❌ HTTP error on page {page_count}: {http_error}")
                        raise RequestException(f"HTTP error: {str(http_error)}")

                except requests.exceptions.Timeout as timeout_error:
                    consecutive_failures += 1
                    logger.error(f"⏱️ Timeout on page {page_count}: {timeout_error}")

                    # Try to extract request_id from timeout response if available
                    try:
                        if hasattr(timeout_error, 'response') and timeout_error.response and timeout_error.response.content:
                            timeout_json = timeout_error.response.json()
                            timeout_request_id = timeout_json.get("request_id", "")
                            if timeout_request_id and not last_request_id:
                                last_request_id = timeout_request_id
                                logger.info(f"🆔 Captured request_id from timeout response: {timeout_request_id}")
                    except:
                        pass  # Ignore JSON parsing errors

                    if consecutive_failures >= max_consecutive_failures:
                        logger.warning(f"⚠️ Page {page_count} timed out, stopping after {consecutive_failures} consecutive failures")
                        # Return partial results if we have any products
                        if products:
                            logger.info(f"🔄 Returning {len(products)} products from {page_count-1} successful pages before request timeout")
                            return {
                                "products": products,
                                "request_id": last_request_id,
                                "total_pages": page_count - 1,
                                "partial_result": True,
                                "timeout_reason": "Request Timeout"
                            }
                        break
                    else:
                        logger.warning(f"⚠️ Page {page_count} timed out, but continuing ({consecutive_failures}/{max_consecutive_failures} failures)")
                        continue

                except Exception as other_error:
                    logger.error(f"❌ Unexpected error on page {page_count}: {other_error}")
                    raise RequestException(f"Unexpected error: {str(other_error)}")

                # Parse JSON response
                try:
                    json_response = response.json()
                except Exception as json_error:
                    logger.error(f"❌ Failed to parse JSON response: {json_error}")
                    logger.error(f"🔍 Response content type: {response.headers.get('content-type', 'unknown')}")
                    logger.error(f"🔍 Response text (first 1000 chars): {response.text[:1000]}")
                    raise RequestException(f"Invalid JSON response from TikTok API: {json_error}")

                if json_response is None:
                    logger.error("❌ JSON response is None")
                    raise RequestException("TikTok API returned null response")

                # Check for TikTok API error response
                api_code = json_response.get("code")
                api_message = json_response.get("message", "No message provided")
                request_id = json_response.get("request_id", "")

                if api_code is not None and api_code != 0:
                    logger.error(f"❌ TikTok API error - Code: {api_code}, Message: {api_message}, Request ID: {request_id}")
                    logger.error(f"🔍 Full API response: {json_response}")
                    raise RequestException(f"TikTok API error (code {api_code}): {api_message}")

                response_data = json_response.get("data", {})
                if not response_data:
                    logger.warning(f"⚠️ No 'data' field in response: {json_response}")

                next_page_token = response_data.get("next_page_token", None)
                page_products = response_data.get("products", [])

                products.extend(page_products)

                # Store the request_id from the last successful page
                last_request_id = request_id
                consecutive_failures = 0  # Reset consecutive failures on success

                # Log pagination progress for large campaigns
                if page_count % 5 == 0 or len(page_products) > 0:
                    logger.info(f"📄 Page {page_count}: +{len(page_products)} products (total: {len(products)}) - Campaign {campaign_id} [Request ID: {request_id}]")

                # Break if no next_page_token or if it's "0" (TikTok's way of indicating no more pages)
                if not next_page_token or next_page_token == "0":
                    logger.info(f"🏁 Pagination complete for campaign {campaign_id} - no more pages [Last Request ID: {last_request_id}]")
                    break

            # Log final results
            if consecutive_failures > 0:
                logger.info(f"⚠️ Partially fetched {len(products)} products for campaign {campaign_id} across {page_count} pages (some pages failed)")
            else:
                logger.info(f"✅ Successfully fetched {len(products)} products for campaign {campaign_id} across {page_count} pages")

            # Check if we hit the potential 200-page API limit
            if page_count == 200 and len(products) == 10000:
                logger.warning(f"🚨 Hit potential TikTok API limit: 200 pages with 10,000 products")
                logger.info(f"🔄 Attempting to get additional products using alternative approach...")

                # Try to get more products using a different strategy
                additional_result = self._get_additional_campaign_products(
                    campaign_id, product_name, product_id, shop_name, category_id,
                    existing_products=products, last_request_id=last_request_id
                )

                if additional_result["products"]:
                    products.extend(additional_result["products"])
                    page_count += additional_result["pages_processed"]
                    last_request_id = additional_result["request_id"] or last_request_id
                    logger.info(f"✅ Retrieved {len(additional_result['products'])} additional products")

            return {
                "products": products,
                "request_id": last_request_id,
                "total_pages": page_count,
                "api_calls_made": 1 + (1 if page_count > 200 else 0)
            }

        except RequestException:
            # Re-raise RequestException as-is (already logged above)
            raise
        except Exception as e:
            logger.error(f"❌ Unexpected error in get_campaign_products_with_request_id: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            raise

    def _get_additional_campaign_products(self, campaign_id, product_name=None, product_id=None,
                                        shop_name=None, category_id=None, existing_products=None,
                                        last_request_id=""):
        """
        Attempt to get additional campaign products beyond the 200-page API limit.

        This method tries different strategies to retrieve products that weren't returned
        in the first API call due to pagination limits.

        Returns:
            Dict containing:
            - products: List of additional products found
            - request_id: Request ID from additional API calls
            - pages_processed: Number of additional pages processed
        """
        try:
            logger.info(f"🔍 Attempting to retrieve additional products for campaign {campaign_id}")

            # Create a set of existing product IDs to avoid duplicates
            existing_product_ids = set()
            if existing_products:
                for product in existing_products:
                    if isinstance(product, dict) and 'product_id' in product:
                        existing_product_ids.add(product['product_id'])

            additional_products = []
            additional_request_id = last_request_id

            # Strategy: Try making another API call with slightly different parameters
            # Sometimes APIs return different results with different category assets
            partner_auth = self.partner_auth_info
            if not partner_auth:
                logger.warning("⚠️ No partner auth info available for additional product retrieval")
                return {"products": [], "request_id": last_request_id, "pages_processed": 0}

            # Get different category assets to try
            try:
                category_assets = CategoryAsset.objects.filter(
                    partner_info__partner_id=partner_auth.partner_id
                ).all()

                # Try with a different category asset if available
                for asset in category_assets[1:2]:  # Try just one alternative
                    logger.info(f"🔄 Trying alternative category asset: {asset.category_name}")

                    # Make a limited API call (just a few pages) with different category
                    result = self._make_limited_product_call(campaign_id, asset.cipher, existing_product_ids)

                    if result["products"]:
                        additional_products.extend(result["products"])
                        additional_request_id = result["request_id"] or additional_request_id
                        logger.info(f"✅ Found {len(result['products'])} additional products")
                        break

            except Exception as category_error:
                logger.warning(f"⚠️ Could not try alternative category assets: {category_error}")

            return {
                "products": additional_products,
                "request_id": additional_request_id,
                "pages_processed": len(additional_products) // 50  # Estimate pages
            }

        except Exception as e:
            logger.error(f"❌ Error in additional product retrieval: {e}")
            return {"products": [], "request_id": last_request_id, "pages_processed": 0}

    def _make_limited_product_call(self, campaign_id, category_cipher, existing_product_ids):
        """Make a limited API call to get additional products with different category cipher."""
        try:
            products = []
            products_url = f"{self.BASE_URL}affiliate_partner/202405/campaigns/{campaign_id}/products"
            partner_auth = self.partner_auth_info

            # Try just 5 pages with different category cipher
            for page in range(1, 6):
                additional_params = {
                    "page_size": 50,
                    "category_asset_cipher": category_cipher,
                }

                signed_url = self.get_signed_url(
                    base_url=products_url,
                    additional_params=additional_params,
                    shop=False
                )

                headers = {
                    "x-tts-access-token": partner_auth.access_token,
                    "Content-Type": "application/json",
                }

                response = self._make_request(
                    method="get",
                    url=signed_url,
                    headers=headers,
                    timeout=60
                )
                response.raise_for_status()

                json_response = response.json()
                response_data = json_response.get("data", {})
                page_products = response_data.get("products", [])
                request_id = json_response.get("request_id", "")

                # Filter out products we already have
                new_products = []
                for product in page_products:
                    if isinstance(product, dict) and product.get('product_id') not in existing_product_ids:
                        new_products.append(product)

                products.extend(new_products)

                # If we found new products or no more pages, break
                if not response_data.get("next_page_token") or len(new_products) == 0:
                    break

                # Add small delay
                import time
                time.sleep(1)

            return {"products": products, "request_id": request_id}

        except Exception as e:
            logger.warning(f"⚠️ Limited product call failed: {e}")
            return {"products": [], "request_id": ""}

    def generate_affiliate_link(
        self,
        campaign_id: str,
        product_id: str,
        creator_commission_rate: int
    ) -> Dict[str, Any]:
        """
        Generate affiliate partner campaign product promotion link.

        Args:
            campaign_id: TikTok campaign ID
            product_id: TikTok product ID
            creator_commission_rate: Commission rate to use (e.g., 1000 = 10.00%)

        Returns:
            Dict containing the generated link and metadata
        """
        logger.info(f"🔗 Generating affiliate link for campaign {campaign_id}, product {product_id}")
        logger.info(f"💰 Using creator commission rate: {creator_commission_rate / 100:.2f}%")

        try:
            # Get partner authentication
            partner_auth = self.partner_auth_info
            if not partner_auth or not partner_auth.access_token:
                raise ValueError("Partner authentication not found")

            # Get Creator matchmaking cipher
            from tiktok.services.partner import PartnerService
            partner_service = PartnerService()

            try:
                # Get all category assets and find the "Creator matchmaking" one
                category_assets = partner_service.get_category_assets(None)
                creator_matchmaking_cipher = None

                # Look for Creator matchmaking category by name (preferred method)
                for asset in category_assets:
                    if hasattr(asset, 'category_name') and 'Creator matchmaking' in asset.category_name:
                        creator_matchmaking_cipher = asset.cipher
                        break

                # If not found by name, look for category_id 839312
                if not creator_matchmaking_cipher:
                    for asset in category_assets:
                        if hasattr(asset, 'category_id') and str(asset.category_id) == '839312':
                            creator_matchmaking_cipher = asset.cipher
                            break

                if not creator_matchmaking_cipher:
                    logger.warning("⚠️ Creator matchmaking cipher not found, using fallback")
                    # Fallback to first cipher if specific one not found
                    saved_ciphers = partner_service.get_category_ciphers(None)
                    creator_matchmaking_cipher = saved_ciphers[0] if saved_ciphers else None

                if not creator_matchmaking_cipher:
                    raise ValueError("No category asset ciphers found")

            except Exception as cipher_error:
                logger.error(f"❌ Error retrieving category asset cipher: {cipher_error}")
                raise ValueError(f"Failed to get Creator matchmaking cipher: {str(cipher_error)}")

            # Prepare the API endpoint
            endpoint = f"/affiliate_partner/202405/campaigns/{campaign_id}/products/{product_id}/promotion_link/generate"

            # Prepare request payload
            payload = {
                "creator_commission_rate": creator_commission_rate
            }

            # Prepare query parameters
            query_params = {
                "category_asset_cipher": creator_matchmaking_cipher
            }

            # logger.info(f"🔧 Request payload: {payload}")
            # logger.info(f"🔑 Using Creator matchmaking cipher: {creator_matchmaking_cipher[:20]}...")

            # Prepare JSON payload for signature
            import json
            payload_json = json.dumps(payload, separators=(",", ":"))

            # Generate signed URL using the existing method pattern
            full_url = f"{self.BASE_URL.rstrip('/')}{endpoint}"

            # logger.info(f"🔧 Full URL before signing: {full_url}")
            # logger.info(f"🔧 Query params: {query_params}")
            # logger.info(f"🔧 Payload JSON: {payload_json}")

            signed_url = self.get_signed_url(
                base_url=full_url,
                body=payload_json,
                additional_params=query_params,
                shop=False,
            )

            # logger.info(f"📍 Using affiliate link generation URL: {signed_url}")

            # Prepare headers
            headers = {
                "x-tts-access-token": partner_auth.access_token,
                "Content-Type": "application/json"
            }

            # Make the API request
            response = self._make_request(
                method="post",
                url=signed_url,
                headers=headers,
                data=payload_json,
                timeout=30
            )

            logger.info(f"� API Response Status: {response.status_code}")

            if response.status_code != 200:
                logger.error(f"❌ API request failed with status {response.status_code}")
                logger.error(f"📄 Response: {response.text}")
                raise Exception(f"TikTok API error: {response.status_code} - {response.text}")

            # Parse response
            response_data = response.json()
            # logger.info(f"�📄 API Response: {response_data}")

            # Check if response indicates success
            if response_data.get("code") != 0:
                error_msg = response_data.get("message", "Unknown error")
                logger.error(f"❌ TikTok API returned error: {error_msg}")
                raise Exception(f"TikTok API error: {error_msg}")

            # Extract link data
            data = response_data.get("data", {})
            # TikTok API returns 'product_promotion_link' not 'promotion_link'
            affiliate_link = data.get("product_promotion_link", "") or data.get("promotion_link", "")
            link_id = data.get("link_id", "")

            # logger.info(f"🔍 Extracted affiliate_link: {affiliate_link}")
            # logger.info(f"🔍 Extracted link_id: {link_id}")

            if not affiliate_link:
                logger.error("❌ No affiliate link returned in response")
                logger.error(f"🔍 Available data keys: {list(data.keys())}")
                raise Exception("No affiliate link generated")

            logger.info(f"✅ Successfully generated affiliate link: {affiliate_link}")

            return {
                "affiliate_link": affiliate_link,
                "link_id": link_id,
                "campaign_id": campaign_id,
                "product_id": product_id,
                "creator_commission_rate": creator_commission_rate,
                "raw_response": response_data
            }

        except Exception as e:
            logger.error(f"❌ Unexpected error in generate_affiliate_link: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            raise RequestException(f"Failed to generate affiliate link: {str(e)}")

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

            # Partner APIs don't use shop ciphers, so use shop=False
            signed_url = self.get_signed_url(
                base_url=category_assets_url,
                shop=False,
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
