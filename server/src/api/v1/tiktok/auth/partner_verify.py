from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiResponse
from tiktok.handlers.auth.partner import TikTokPartnerAuthHandler
from core.constants import TIKTOK_AUTH


class TikTokPartnerVerifyAuthView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_AUTH],
        operation_id="tt_partner_auth_verify",
        summary="Verify TikTok Partner Authentication",
        description="Check if user has TikTok Partner authentication or provide authorization link",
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
            200: OpenApiResponse(description="Authentication status or authorization link"),
            400: OpenApiResponse(description="Invalid discord_id parameter"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def get(self, request):
        return TikTokPartnerAuthHandler().tiktok_partner_auth_verify(request)


class TikTokPartnerInfoView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_AUTH],
        operation_id="tt_partner_get_info",
        summary="Get TikTok Partner Information",
        description="Retrieve partner authentication information for a user",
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
            200: OpenApiResponse(description="Partner information retrieved successfully"),
            400: OpenApiResponse(description="Invalid discord_id parameter"),
            404: OpenApiResponse(description="Partner information not found"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def get(self, request):
        return TikTokPartnerAuthHandler().get_partner_info(request)
