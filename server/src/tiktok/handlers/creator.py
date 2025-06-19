from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import CreatorAPI, SellerAPI
from ..serializers.products import ShowCaseProductAddSerializer
from ..services.user import UserService
from ..commons import prepare_creator_auth_link
from tiktok.utils.stats import check_creator_qualify_brand_stats
from tiktok.utils.check_commission_rate import (
    check_if_current_commission_rate_is_highest,
)


class ShowCaseProductHandler(ResponseMixin):
    def __init__(self) -> None:
        self.creator_api = CreatorAPI()

    def add_to_showcase(self, request):
        try:
            serializer = ShowCaseProductAddSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )
            discord_id = serializer.validated_data.get("discord_id")

            if not UserService().check_if_user_exists(discord_id):
                return self.success_response(
                    data=prepare_creator_auth_link(discord_id),
                    message="Please Auth the creator with TikTok App first.",
                )
            creator_stats = self.creator_api.get_creator_stats(discord_id)
            if not check_creator_qualify_brand_stats(
                serializer.validated_data.get("brand_stats"), creator_stats
            ):
                return self.failure_response(
                    message="Creator doesn't qualify for this brand requirements. Please try later someday."
                )
            creator_marketplace_performance = self.creator_api.get_creator_marketplace_performance(discord_id)
            
            # TODO: Once we will get the DB of Products along with commission rates, check if anyother product has more commission rate than the one user is trying to add.
            creator_showcase_products = self.creator_api.get_the_showcase_products(
                discord_id=discord_id,
            )
            # TODO: Get product id using product link, so we can get the product object from client DB to check the commision rate
            if not check_if_current_commission_rate_is_highest(
                current_commission_rate=serializer.validated_data.get(
                    "commission_rate"
                ),
                showcase_products=creator_showcase_products,
            ):
                pass
            self.creator_api.add_product_to_showcase(serializer.validated_data)
            return self.success_response(
                message="Successfully added the show case product."
            )
        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            return self.error_response(
                message="Invalid data provided.",
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=str(e),
            )
