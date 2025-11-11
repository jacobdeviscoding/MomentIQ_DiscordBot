import hashlib
import hmac
import time
from core.logger import logger
import requests
from urllib.parse import parse_qs, urlencode, urlparse
from django.conf import settings
from tiktok.services.tiktok_creator import CreatorAuthService, SellerAuthService, PartnerAuthService


class TikTokAuthMixin:
    """
    Mixin to handle TikTok Shop authentication and request signing.

    Requirements:
    - The class using this mixin must define `self.user`.
    """

    @property
    def creator_auth_info(self):
        """Lazily fetch TikTok shop authorization info."""
        if not hasattr(self, "_creator_auth_info"):
            auth_info = CreatorAuthService().get_creator_auth_info(self.user)  # type: ignore
            if not auth_info:
                raise ValueError(
                    f"No shop authorization information found for user {self.user.id}"  # type: ignore
                )
            self._creator_auth_info = auth_info
        return self._creator_auth_info

    @property
    def seller_auth_info(self):
        """Lazily fetch TikTok seller authorization info."""
        if not hasattr(self, "_seller_auth_info"):
            auth_info = SellerAuthService().get_seller_auth_info()
            if not auth_info:
                raise ValueError(
                    f"No seller authorization information."  # type: ignore
                )
            self._seller_auth_info = auth_info
        return self._seller_auth_info

    @property
    def partner_auth_info(self):
        """Lazily fetch TikTok partner authorization info."""
        if not hasattr(self, "_partner_auth_info"):
            auth_info = PartnerAuthService().get_partner_auth_info(self.user)
            if not auth_info:
                raise ValueError(
                    f"No partner authorization information found for user {self.user}"
                )
            self._partner_auth_info = auth_info
        return self._partner_auth_info

    @property
    def base_headers(self):
        """Return headers required for TikTok API requests."""
        return {
            "x-tts-access-token": self.creator_auth_info.access_token,
            "Content-Type": "application/json",
        }

    def _get_base_params(self, shop, access_token, auth):
        """Return parameters required for TikTok API requests."""
        if auth:
            return {
                "access_token": access_token,
                "app_key": settings.APP_KEY,
                "timestamp": self._generate_timestamp(),
            }
        elif shop:
            return {
                "shop_cipher": self.seller_auth_info.shop_cipher,
                "access_token": self.seller_auth_info.access_token,
                "app_key": settings.APP_KEY,
                "timestamp": self._generate_timestamp(),
            }
        else:
            return {
                "access_token": self.creator_auth_info.access_token,
                "app_key": settings.APP_KEY,
                "timestamp": self._generate_timestamp(),
            }

    def get_signed_url(
        self,
        base_url,
        body=None,
        additional_params=None,
        shop=False,
        shop_access_token=None,
        auth=False,
    ):
        """
        Generate a signed TikTok API URL.

        :param base_url: TikTok API endpoint.
        :param body: Optional request body (for signing).
        :param additional_params: Extra query params.
        :param include_shop_cipher: Whether to include shop_cipher in signed params.
        :return: Fully signed request URL.
        """
        params = self._get_base_params(shop, shop_access_token, auth)

        query_string = self._build_query_params(params, additional_params)
        unsigned_url = f"{base_url}?{query_string}"

        signature = self._generate_signature(
            url=unsigned_url, body=body, app_secret=settings.APP_SECRET
        )
        return f"{unsigned_url}&sign={signature}"

    def _build_query_params(self, base_params, additional_params=None):
        """Safely merge and encode query parameters."""
        params = base_params.copy()
        if additional_params:
            params.update(additional_params)
        return urlencode(params, safe=",")

    def _generate_timestamp(self):
        """Generate a current Unix timestamp."""
        return int(time.time())

    def _generate_signature(self, url, body, app_secret):
        """
        Generate a TikTok signature for secure API requests.

        Args:
            url: Full URL (with query string)
            body: POST body as raw string (if any)
            app_secret: TikTok Shop app secret

        Returns:
            str: HMAC SHA256 signature
        """
        parsed_url = urlparse(url)
        query_params = parse_qs(parsed_url.query)

        query_params = {
            key: value[0]
            for key, value in query_params.items()
            if key not in ["sign", "access_token"]
        }

        sorted_keys = sorted(query_params.keys())

        parameter_str = parsed_url.path
        for key in sorted_keys:
            parameter_str += key + query_params[key]

        if body:
            parameter_str += body

        signature_string = f"{app_secret}{parameter_str}{app_secret}"
        hmac_obj = hmac.new(
            app_secret.encode("utf-8"), signature_string.encode("utf-8"), hashlib.sha256
        )
        return hmac_obj.hexdigest()

    def _make_request(self, method, url, headers, data=None, timeout=30):
        """Make HTTP request with retry logic for all exceptions."""
        try:
            # Log request details (without sensitive data)
            safe_headers = {k: v for k, v in headers.items() if k.lower() not in ['x-tts-access-token', 'authorization']}
            safe_headers_with_token_info = dict(safe_headers)
            if 'x-tts-access-token' in headers:
                token_length = len(headers['x-tts-access-token']) if headers['x-tts-access-token'] else 0
                safe_headers_with_token_info['x-tts-access-token'] = f"[TOKEN_LENGTH:{token_length}]"

            # logger.info(f"🌐 Making {method.upper()} request to URL (length: {len(url)})")
            # logger.info(f"🔧 Request headers: {safe_headers_with_token_info}")
            # logger.info(f"📦 Request data length: {len(data) if data else 0}")
            # logger.info(f"⏱️ Request timeout: {timeout}s")

            if method.lower() == "get":
                response = requests.get(url=url, headers=headers, timeout=timeout)
            elif method.lower() == "post":
                response = requests.post(
                    url=url, headers=headers, data=data, timeout=timeout
                )
            elif method.lower() == "delete":
                response = requests.delete(
                    url=url, headers=headers, data=data, timeout=timeout
                )
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            # logger.info(f"✅ Request completed - Status: {response.status_code}, Response size: {len(response.content)} bytes")
            return response

        except requests.exceptions.Timeout as e:
            logger.error(f"⏱️ Request timeout after {timeout}s: {str(e)}")
            logger.error(f"🔍 URL length: {len(url)}, Method: {method.upper()}")
            time.sleep(1)
            raise
        except requests.exceptions.ConnectionError as e:
            logger.error(f"🔌 Connection error: {str(e)}")
            logger.error(f"🔍 URL length: {len(url)}, Method: {method.upper()}")
            time.sleep(1)
            raise
        except requests.exceptions.HTTPError as e:
            # Get response status code if available
            status_code = getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
            response_text = getattr(e.response, 'text', '')[:200] if hasattr(e, 'response') else ''

            logger.error(f"📡 HTTP error: {str(e)}")
            logger.error(f"🔍 URL length: {len(url)}, Method: {method.upper()}")
            if status_code:
                logger.error(f"🔍 HTTP Status Code: {status_code}")
                if response_text:
                    logger.error(f"🔍 Response text (first 200 chars): {response_text}")

                # Log specific guidance for common server errors
                if status_code == 504:
                    logger.error("⚠️ 504 Gateway Timeout - TikTok servers are overloaded or slow")
                    logger.error("💡 This error will be retried automatically by the calling code")
                elif status_code == 502:
                    logger.error("⚠️ 502 Bad Gateway - TikTok server configuration issue")
                elif status_code == 503:
                    logger.error("⚠️ 503 Service Unavailable - TikTok service temporarily down")
                elif status_code >= 500:
                    logger.error(f"⚠️ {status_code} Server Error - TikTok internal server issue")

            time.sleep(1)
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"🌐 Request exception: {str(e)}")
            logger.error(f"🔍 URL length: {len(url)}, Method: {method.upper()}")
            time.sleep(1)
            raise
        except Exception as e:
            error_type = type(e).__name__
            error_msg = str(e)
            logger.error(f"❌ Unexpected error in _make_request: {error_type}: {error_msg}")
            logger.error(f"🔍 URL length: {len(url)}, Method: {method.upper()}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            time.sleep(1)
            raise
