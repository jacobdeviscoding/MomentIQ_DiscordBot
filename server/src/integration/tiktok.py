import time
import requests
from django.conf import settings
from core.utils.tiktok import generate_signature
from rest_framework.exceptions import ValidationError, AuthenticationFailed
from rest_framework.status import (
    HTTP_401_UNAUTHORIZED,
    HTTP_500_INTERNAL_SERVER_ERROR,
    HTTP_400_BAD_REQUEST,
    HTTP_408_REQUEST_TIMEOUT,
)


class TikTokCreatorAPI:
    BASE_URL = settings.BASE_URL
    AUTH_URL = settings.AUTH_URL
    TOKEN_URL = settings.TOKEN_URL
    APP_SECRET = settings.APP_SECRET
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

    def get_authorized_shops(self, access_token):
        """
        Make a GET request to the TikTok API to retrieve authorized shops.
        Raises exceptions for different error cases.
        """
        base_url = "https://open-api.tiktokglobalshop.com/authorization/202309/shops"
        headers = {
            "Content-Type": "application/json",
            "x-tts-access-token": access_token,
        }
        timestamp = int(time.time())

        query_params = (
            f"access_token={access_token}"
            f"&app_key={self.APP_KEY}"
            f"&timestamp={timestamp}"
        )

        unsigned_url = f"{base_url}?{query_params}"
        signature = generate_signature(
            url=unsigned_url, body=None, app_secret=self.APP_SECRET
        )
        signed_url = f"{unsigned_url}&sign={signature}"

        try:
            response = requests.get(signed_url, headers=headers)
            response.raise_for_status()
            data = response.json()
            if "error" in data:
                raise ValidationError(
                    f"TikTok API error: {data.get('error_description', 'Unknown error')}"
                )

            if not data.get("data") or not data["data"].get("shops"):
                raise ValidationError("No authorized shops found in the response")

            return data

        except Exception as e:
            raise ValidationError(f"Unexpected error: {str(e)}")

    def fetch_data(self, url, method="GET", headers=None, data=None):
        """
        Fetch data from the TikTok API using the provided method and headers.
        Raises DRF exceptions based on the failure type.
        """
        try:
            if method == "GET":
                response = requests.get(url, headers=headers)
            elif method == "POST":
                response = requests.post(url, data=data, headers=headers)
            else:
                raise ValueError("Unsupported HTTP method provided")

            response.raise_for_status()
            return response.json()
        # TODO: will optimize the exceptions
        except requests.exceptions.Timeout:
            raise ValidationError(
                "Request to TikTok API timed out.", code=HTTP_408_REQUEST_TIMEOUT
            )
        except requests.exceptions.RequestException as e:
            if e.response is not None and e.response.status_code == 401:
                raise AuthenticationFailed(e.response.text, code=HTTP_401_UNAUTHORIZED)
            else:
                raise ValidationError(
                    f"API request failed: {str(e)}", code=HTTP_400_BAD_REQUEST
                )

        except ValueError as e:
            raise ValidationError(
                f"Invalid method or error in request: {str(e)}",
                code=HTTP_400_BAD_REQUEST,
            )

        except Exception as e:
            raise ValidationError(
                f"An unexpected error occurred: {str(e)}",
                code=HTTP_500_INTERNAL_SERVER_ERROR,
            )

