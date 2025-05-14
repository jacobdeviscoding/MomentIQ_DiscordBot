from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from tiktok.handlers.creator import ShowCaseProductHandler
from core.constants import TIKTOK_SHOWCASE_PRODUCT
from tiktok.serializers.products import ShowCaseProductAddSerializer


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
