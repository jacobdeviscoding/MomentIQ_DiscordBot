from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema
from drf_spectacular.openapi import OpenApiResponse
from core.constants import TIKTOK_COLLABORATIONS
from tiktok.handlers.collaborations import TargetCollaborationHandler
from tiktok.serializers.collaborations import (
    TargetCollaborationSearchSerializer,
    TargetCollaborationResponseSerializer
)


class SearchTargetCollaborationsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_COLLABORATIONS],
        operation_id="tt_seller_search_target_collaborations",
        summary="Search Target Collaborations",
        description="Search for target collaborations based on various criteria including creator status, sample settings, and collaboration status.",
        request=TargetCollaborationSearchSerializer,
        responses={
            200: OpenApiResponse(
                description="Target collaborations retrieved successfully",
                response=TargetCollaborationResponseSerializer
            ),
            400: OpenApiResponse(description="Invalid request data"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def post(self, request):
        return TargetCollaborationHandler().search_target_collaborations(request)
