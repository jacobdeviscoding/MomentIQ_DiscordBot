from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiResponse, extend_schema
from tiktok.handlers.orders import CreatorAffiliateOrderHandler
from core.constants import TIKTOK_ORDERS
from tiktok.serializers.orders import (
    CreatorAffiliateOrderSearchSerializer,
    CreatorAffiliateOrderResponseSerializer,
    OpenCollaborationProductsSearchSerializer
)


class SearchCreatorAffiliateOrdersView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_ORDERS],
        operation_id="tt_creator_search_affiliate_orders",
        summary="Search Creator Affiliate Orders",
        description="""Search for TikTok creator affiliate orders with optional time filtering.

**Time Filters:**
- `create_time_ge`: Filter orders created on or after this Unix timestamp. If create_time_ge is filled but create_time_lt is empty, create_time_lt will default to the current time.
- `create_time_lt`: Filter orders created before this Unix timestamp. If create_time_lt is filled but create_time_ge is empty, create_time_ge will default to the earliest shop time.

**Response includes:**
- Order ID, creation time, delivery time, status
- SKU details with product info, pricing, commission rates
- Estimated and actual commission amounts
- Shop and campaign information

**Order Statuses:**
- `SETTLED`: Order has been settled and commission paid
- `PENDING`: Order is pending settlement
- `CANCELLED`: Order was cancelled
""",
        request=CreatorAffiliateOrderSearchSerializer,
        responses={
            200: OpenApiResponse(
                description="Affiliate orders retrieved successfully",
                response=CreatorAffiliateOrderResponseSerializer
            ),
            400: OpenApiResponse(description="Invalid request data"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def post(self, request):
        return CreatorAffiliateOrderHandler().search_affiliate_orders(request)


class GetOpenCollaborationProductsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_ORDERS],
        operation_id="tt_creator_get_open_collaboration_products",
        summary="Get Open Collaboration Products",
        description="""Get open collaboration product list by product IDs.

**Request:**
- `discord_id`: Discord ID of the creator
- `product_ids`: List of product IDs to fetch

**Response includes:**
- Product details for the specified product IDs
- Commission rates and pricing information
""",
        request=OpenCollaborationProductsSearchSerializer,
        responses={
            200: OpenApiResponse(description="Products retrieved successfully"),
            400: OpenApiResponse(description="Invalid request data"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def post(self, request):
        return CreatorAffiliateOrderHandler().get_open_collaboration_products(request)

