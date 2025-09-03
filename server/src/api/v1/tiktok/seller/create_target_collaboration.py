from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from tiktok.handlers.collaborations import TargetCollaborationHandler
from core.constants import TIKTOK_TARGET_COLLABORATION
from tiktok.serializers.collaborations import (
    CreateTargetCollaborationSerializer,
    CreateTargetCollaborationResponseSerializer
)


class CreateTargetCollaborationView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_TARGET_COLLABORATION],
        operation_id="tt_seller_create_target_collaboration",
        summary="Create Target Collaboration",
        description="Create a target collaboration for TikTok seller to invite creators",
        request=CreateTargetCollaborationSerializer,
        responses={
            200: OpenApiResponse(
                description="Target collaboration created successfully",
                response=CreateTargetCollaborationResponseSerializer
            ),
            400: OpenApiResponse(description="Invalid data"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def post(self, request):
        return TargetCollaborationHandler().create_target_collaboration(request)
