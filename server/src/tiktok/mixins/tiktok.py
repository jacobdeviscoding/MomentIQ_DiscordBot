import hashlib
import hmac
import time
from urllib.parse import parse_qs, urlencode, urlparse

from django.conf import settings

from core.services.auth import TikTokAuthService


class TikTokAuthMixin:
    """
    Mixin to handle TikTok Shop authentication and request signing.

    Requirements:
    - The class using this mixin must define `self.user`.
    """

    @property
    def shop_auth_info(self):
        """Lazily fetch TikTok shop authorization info."""
        if not hasattr(self, "_shop_auth_info"):
            auth_info = TikTokAuthService().get_shop_auth_info(self.user)  # type: ignore
            if not auth_info:
                raise ValueError(
                    f"No shop authorization information found for user {self.user.id}"  # type: ignore
                )
            self._shop_auth_info = auth_info
        return self._shop_auth_info

    @property
    def base_headers(self):
        """Return headers required for TikTok API requests."""
        return {
            "x-tts-access-token": self.shop_auth_info.access_token,
        }

    def _get_base_params(self):
        """Return parameters required for TikTok API requests."""
        return {
            "access_token": self.shop_auth_info.access_token,
            "app_key": settings.APP_KEY,
            "shop_cipher": self.shop_auth_info.shop_cipher,
            "shop_id": self.shop_auth_info.shop_id,
            "timestamp": self._generate_timestamp(),
        }

    def get_signed_url(
        self, base_url, body=None, additional_params=None, include_shop_cipher=True
    ):
        """
        Generate a signed TikTok API URL.

        :param base_url: TikTok API endpoint.
        :param body: Optional request body (for signing).
        :param additional_params: Extra query params.
        :param include_shop_cipher: Whether to include shop_cipher in signed params.
        :return: Fully signed request URL.
        """
        params = self._get_base_params()
        if not include_shop_cipher:
            params.pop("shop_cipher", None)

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
