from core.responses import ResponseMixin
from integration.tiktok import TikTokCreatorAPI
from rest_framework import status
from tiktok.services.tiktok_creator import CreatorAuthService
from src.tiktok.services.user import UserService
from core.logger import logger
from core.responses import Response
from tiktok.commons import prepare_creator_auth_link


class TiktokAuthHandler(ResponseMixin):
    def __init__(self) -> None:
        self.creator_api = TikTokCreatorAPI()

    def tiktok_auth_callback(self, request):
        code = request.query_params.get("code")
        state = request.query_params.get("state")
        if not code or not status:
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors="Code or State Not provided.",
            )
        try:
            user = UserService().get_create_user(state)
            response = self.creator_api.exchange_code_for_token(code)
            CreatorAuthService().update_or_create_auth_info(response, user)
        except Exception as e:
            logger.error(e)
            raise

    def tiktok_auth_verify(self, request):
        discord_id = request.query_params.get("discord_id")
        if not UserService().check_if_user_exists(discord_id):
            return self.success_response(
                data=prepare_creator_auth_link(discord_id),
                message="Please Auth the creator with TikTok App first.",
            )
        return self.success_response(message="User is already authenticated.")
