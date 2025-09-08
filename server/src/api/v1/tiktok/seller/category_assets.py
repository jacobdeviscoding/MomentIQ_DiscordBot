from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from tiktok.handlers.category_assets import CategoryAssetHandler
from core.constants import TIKTOK_CAMPAIGNS
from tiktok.serializers.category_assets import (
    CategoryAssetRequestSerializer,
    CategoryAssetResponseSerializer
)


class GetAndSaveCategoryAssetsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_seller_get_save_category_assets",
        summary="Get and Save Category Assets",
        description="Retrieve authorized category assets from TikTok API and save them to database",
        request=CategoryAssetRequestSerializer,
        responses={
            200: OpenApiResponse(
                description="Category assets retrieved and saved successfully",
                response=CategoryAssetResponseSerializer
            ),
            400: OpenApiResponse(description="Invalid data"),
            404: OpenApiResponse(description="No category assets found"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def post(self, request):
        return CategoryAssetHandler().get_and_save_category_assets(request)


class GetSavedCategoryAssetsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_seller_get_saved_category_assets",
        summary="Get Saved Category Assets",
        description="Retrieve saved category assets from database",
        parameters=[
            OpenApiParameter(
                name="discord_id",
                description="Discord ID of the user",
                required=True,
                type=str,
                location=OpenApiParameter.QUERY
            )
        ],
        responses={
            200: OpenApiResponse(
                description="Saved category assets retrieved successfully"
            ),
            400: OpenApiResponse(description="Invalid discord_id parameter"),
            404: OpenApiResponse(description="No saved category assets found"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def get(self, request):
        return CategoryAssetHandler().get_saved_category_assets(request)
