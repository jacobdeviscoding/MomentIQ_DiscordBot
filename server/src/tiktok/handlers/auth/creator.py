from django.http import HttpResponse
from rest_framework.exceptions import ValidationError
from core.responses import ResponseMixin
from integration.tiktok import TikTokCreatorAPI
from rest_framework import status
from tiktok.services.tiktok_creator import CreatorAuthService, SellerAuthService, PartnerAuthService
from tiktok.services.user import UserService
from core.logger import logger
from core.responses import Response
from tiktok.commons import prepare_creator_auth_link, get_success_html, get_failure_html


class TiktokAuthHandler(ResponseMixin):
    def __init__(self) -> None:
        self.creator_api = TikTokCreatorAPI()
        self.seller_auth_service = SellerAuthService()
        self.partner_auth_service = PartnerAuthService()

    def tiktok_auth_callback(self, request):
        code = request.query_params.get("code")
        state = request.query_params.get("state")
        if not state and code:
            # If state is not provided, we cannot proceed with the Seller authentication
            response = self.creator_api.exchange_code_for_token(code)
            self.seller_auth_service.update_or_create_seller_auth_info(response)
            html_content = get_success_html()
            return HttpResponse(html_content, content_type="text/html")
        if not code or not state:
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors="Code or State Not provided.",
            )
        try:
            user = UserService().get_create_user(state)
            response = self.creator_api.exchange_code_for_token(code)
            CreatorAuthService().update_or_create_auth_info(response, user, state)
            html_content = get_success_html()
        except ValidationError as err:
            print("Validation error: {}".format(err))
            error_msg = "This shop  is already associated with another user"
            html_content = get_failure_html(error_msg)
        except Exception as err:
            print("Exception: {}".format(err))
            error_msg = "An error occurred"
            html_content = get_failure_html(error_msg)
        return HttpResponse(html_content, content_type="text/html")

    def tiktok_auth_verify(self, request):
        discord_id = request.query_params.get("discord_id")
        if not UserService().check_if_user_exists(discord_id):
            return self.success_response(
                data=prepare_creator_auth_link(discord_id),
                message="Please Auth the creator with TikTok App first.",
            )
        return self.success_response(message="User is already authenticated.")

    def tiktok_partner_auth_callback(self, request):
        """
        Handle TikTok Partner authorization callback.

        Args:
            request: HTTP request containing code and state parameters

        Returns:
            HttpResponse with success or failure HTML
        """
        code = request.query_params.get("code")
        state = request.query_params.get("state")  # This should be the discord_id

        if not code:
            error_msg = "Authorization code not provided"
            html_content = get_failure_html(error_msg)
            return HttpResponse(html_content, content_type="text/html")

        try:
            logger.info(f"🔧 DEBUG: Partner callback - code: {code[:20]}..., state: {state}")

            # Exchange code for token
            response = self.creator_api.exchange_code_for_token(code)
            logger.info(f"🔧 DEBUG: Token exchange response keys: {list(response.keys()) if response else 'None'}")

            # Save partner auth info with discord_id from state
            self.partner_auth_service.update_or_create_partner_auth_info(response, state)

            logger.info(f"✅ Successfully authorized partner for discord_id: {state}")
            html_content = get_success_html()

        except ValidationError as err:
            logger.error(f"Validation error in partner auth: {err}")
            error_msg = "Partner authorization validation failed"
            html_content = get_failure_html(error_msg)

        except Exception as err:
            logger.error(f"Exception in partner auth: {err}")
            error_msg = "An error occurred during partner authorization"
            html_content = get_failure_html(error_msg)

        return HttpResponse(html_content, content_type="text/html")
