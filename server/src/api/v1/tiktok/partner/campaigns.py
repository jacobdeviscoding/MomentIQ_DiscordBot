from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from tiktok.handlers.campaigns import CampaignHandler
from core.constants import TIKTOK_CAMPAIGNS
from tiktok.serializers.campaigns import (
    CampaignSearchSerializer,
    CampaignResponseSerializer
)


class GetCampaignsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_get_campaigns",
        summary="Get Campaigns",
        description="Retrieve campaigns for TikTok affiliate partner with campaign IDs",
        request=CampaignSearchSerializer,
        responses={
            200: OpenApiResponse(
                description="Campaigns retrieved successfully",
                response=CampaignResponseSerializer
            ),
            400: OpenApiResponse(description="Invalid data"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def post(self, request):
        return CampaignHandler().get_campaigns(request)
