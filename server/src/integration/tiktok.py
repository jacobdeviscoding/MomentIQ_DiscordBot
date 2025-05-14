import time
import requests
from django.conf import settings
from core.services.tiktok_creator import CreatorAuthService
from rest_framework.exceptions import ValidationError, AuthenticationFailed
from tiktok.mixins.tiktok import TikTokAuthMixin


class TikTokCreatorAPI:
    BASE_URL = settings.BASE_URL
    AUTH_URL = settings.AUTH_URL
    TOKEN_URL = settings.TOKEN_URL
    APP_SECRET = settings.APP_SECRET
    APP_KEY = settings.APP_KEY
    TIKTOK_REFRESH_URL = settings.TIKTOK_REFRESH_URL

    def refresh_access_token(self, refresh_token):
        params = {
            "app_key": settings.APP_KEY,
            "app_secret": settings.APP_SECRET,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
        response = requests.get(self.TIKTOK_REFRESH_URL, params=params)
        return response.json()

    def exchange_code_for_token(self, code):
        params = {
            "app_key": self.APP_KEY,
            "app_secret": self.APP_SECRET,
            "auth_code": code,
            "grant_type": "authorized_code",
        }
        response = requests.get(self.TOKEN_URL, params=params)
        return response.json()



class ProductsAPI(TikTokAuthMixin):
    def showcase_product(self, data: dict[str:any]):
        showcase_products_url = (
            f"{self.BASE_URL}affiliate_creator/202405/showcases/products/add"
        )
        self.user = data.get("discord_id")
        payload = {
            "add_type": data.get("add_type"),
            "product_ids": data.get("product_ids"),
            "product_link": data.get("product_link"),
        }
        signed_url = self.get_signed_url(showcase_products_url, payload)
        resp = self._make_request(
            method="post",
            url=signed_url,
            headers=self.base_headers,
            timeout=30,
        )

        result = resp.json()
        return result
