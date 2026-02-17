from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from tiktok.handlers.creator import ShowCaseProductHandler
from core.constants import TIKTOK_SHOWCASE_PRODUCT
from tiktok.serializers.products import (
    ShowCaseProductAddSerializer,
    GetShowcaseProductsSerializer,
    GetShowcaseProductsResponseSerializer,
    DirectShowcaseAddSerializer,
)


class AddShowcaseProductsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_SHOWCASE_PRODUCT],
        operation_id="tt_creator_add_show_case_products",
        summary="Add Showcase Products",
        request=ShowCaseProductAddSerializer,
        responses={
            200: OpenApiResponse(
                description="Add Showcase Products successfully",
            ),
            400: OpenApiResponse(description="Invalid data"),
            404: OpenApiResponse(description="Product data invalid"),
        },
    )
    def post(self, request):
        return ShowCaseProductHandler().add_to_showcase(request)


class GetShowcaseProductsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_SHOWCASE_PRODUCT],
        operation_id="tt_creator_get_showcase_products",
        summary="Get Showcase Products",
        description="Retrieve all showcase products for a TikTok creator",
        parameters=[
            OpenApiParameter(
                name="discord_id",
                description="Discord ID of the creator",
                required=True,
                type=str,
                location=OpenApiParameter.QUERY
            )
        ],
        responses={
            200: OpenApiResponse(
                description="Showcase products retrieved successfully",
                response=GetShowcaseProductsResponseSerializer
            ),
            400: OpenApiResponse(description="Invalid discord_id parameter"),
            404: OpenApiResponse(description="Creator not found or not authenticated"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def get(self, request):
        return ShowCaseProductHandler().get_showcase_products(request)


class AddShowcaseProductsDirectView(APIView):
    """
    Fast endpoint to add products to showcase directly.
    Skips fetching/comparing existing showcase products.
    Only makes 1 TikTok API call instead of 3.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_SHOWCASE_PRODUCT],
        operation_id="tt_creator_add_showcase_products_direct",
        summary="Add Showcase Products (Direct - Fast)",
        description="""
        **Fast endpoint** that adds products to showcase directly without comparison.

        This endpoint is faster because it:
        - ❌ Does NOT fetch existing showcase products
        - ❌ Does NOT compare commission rates
        - ❌ Does NOT remove existing products
        - ✅ Only makes 1 TikTok API call (add_product_to_showcase)

        Use this when you already have the affiliate links ready and don't need to check
        if the product already exists in the showcase with a different commission rate.
        """,
        request=DirectShowcaseAddSerializer,
        responses={
            200: OpenApiResponse(
                description="Products added to showcase successfully",
            ),
            400: OpenApiResponse(description="Invalid data"),
            500: OpenApiResponse(description="TikTok API error"),
        },
    )
    def post(self, request):
        return ShowCaseProductHandler().add_to_showcase_direct(request)
