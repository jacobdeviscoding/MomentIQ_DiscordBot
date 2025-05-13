from core.responses import ResponseMixin
from integration.tiktok import TikTokCreatorAPI
from rest_framework.exceptions import ValidationError
from core.services.tiktok_creator import CreatorAuthService
from core.services.user import UserService
from core.logger import logger


class TiktokAuthHandler(ResponseMixin):
    def __init__(self) -> None:
        self.creator_api = TikTokCreatorAPI()

    def tiktok_auth_callback(self, request):
        code = request.query_params.get("code")
        state = request.query_params.get("state")
        if not code:
            raise ValidationError("code not provided")
        try:
            user = UserService().get_user(state)
            response = self.creator_api.exchange_code_for_token(code)
            CreatorAuthService().update_or_create_shop_auth_info(response, user)
        except Exception as e:
            logger.error(e)
            raise
