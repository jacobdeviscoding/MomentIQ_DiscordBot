from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema, OpenApiParameter
from tiktok.handlers.auth.creator import TiktokAuthHandler
from core.constants import TIKTOK_AUTH


class TikTokPartnerCallBackView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_AUTH],
        operation_id="tt_partner_auth_callback",
        summary="TikTok Partner Authorization Callback",
        description="Handle TikTok Partner authorization callback and save partner auth info",
        parameters=[
            OpenApiParameter(
                name="code",
                description="Authorization code from TikTok",
                required=True,
                type=str,
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name="state",
                description="Discord ID of the user",
                required=True,
                type=str,
                location=OpenApiParameter.QUERY
            )
        ],
        responses={
            200: "HTML response with success or failure message"
        },
    )
    def get(self, request):
        return TiktokAuthHandler().tiktok_partner_auth_callback(request)
