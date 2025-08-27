from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema
from drf_spectacular.openapi import OpenApiResponse
from core.constants import TIKTOK_ORDERS
from tiktok.handlers.orders import OrderHandler
from tiktok.serializers.orders import (
    OrderSearchSerializer,
    OrderSearchResponseSerializer
)


class SearchOrdersView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_ORDERS],
        operation_id="tt_seller_search_orders",
        summary="Search Orders",
        description="Search for TikTok Shop orders based on various criteria including order status, shipping type, time ranges, and other filters. Returns order details including payment information, recipient address, and line items.",
        request=OrderSearchSerializer,
        responses={
            200: OpenApiResponse(
                description="Orders retrieved successfully",
                response=OrderSearchResponseSerializer
            ),
            400: OpenApiResponse(description="Invalid request data"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def post(self, request):
        return OrderHandler().search_orders(request)
