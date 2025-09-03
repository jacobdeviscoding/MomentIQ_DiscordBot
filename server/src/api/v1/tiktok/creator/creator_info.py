from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from tiktok.handlers.creator_info import CreatorInfoHandler
from core.constants import TIKTOK_AUTH
from tiktok.serializers.creator_info import (
    CreatorInfoRequestSerializer,
    CreatorInfoResponseSerializer
)


class CreatorInfoView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_AUTH],
        operation_id="tt_creator_get_info",
        summary="Get Creator Information",
        description="Retrieve creator information including username, discord_id, and creator_user_id",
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
                description="Creator information retrieved successfully",
                response=CreatorInfoResponseSerializer
            ),
            400: OpenApiResponse(description="Invalid discord_id parameter"),
            404: OpenApiResponse(description="Creator not found"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def get(self, request):
        return CreatorInfoHandler().get_creator_info(request)
