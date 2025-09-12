from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from tiktok.handlers.sample_applications import SampleApplicationHandler
from core.constants import TIKTOK_SAMPLE_APPLICATIONS
from tiktok.serializers.sample_applications import (
    SampleApplicationSearchSerializer,
    SampleApplicationResponseSerializer
)


class SearchSampleApplicationsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_SAMPLE_APPLICATIONS],
        operation_id="tt_creator_search_sample_applications",
        summary="Search Sample Applications",
        description="Search for TikTok creator sample applications with optional status filtering. Returns detailed information about sample applications including product details, order information, and creator fulfillment status.",
        request=SampleApplicationSearchSerializer,
        responses={
            200: OpenApiResponse(
                description="Sample applications retrieved successfully",
                response=SampleApplicationResponseSerializer
            ),
            400: OpenApiResponse(description="Invalid request data"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def post(self, request):
        return SampleApplicationHandler().search_sample_applications(request)
