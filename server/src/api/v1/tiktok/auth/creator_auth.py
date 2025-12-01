from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from tiktok.handlers.auth.creator import TiktokAuthHandler
from core.constants import TIKTOK_AUTH


class TikTokCallBackView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(exclude=True)
    def get(self, request):
        return TiktokAuthHandler().tiktok_auth_callback(request)


class TikTokVerifyAuthView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(exclude=False)
    @extend_schema(
        tags=[TIKTOK_AUTH],
        operation_id="tt_creator_auth_verify",
        summary="Verify TikTok Creator authorization",
        description="This endpoint verifies the TikTok Creator authorization by checking the access token.",
        parameters=[
            OpenApiParameter(
                name="discord_id",
                description="Discord ID of the user to verify authorization.",
                type=OpenApiTypes.STR,
            )
        ],
        responses={
            200: {
                "description": "Successful verification of TikTok Creator authorization.",
                "content": {
                    "application/json": {
                        "example": {"message": "Authorization verified successfully."},
                    }
                },
            },
            400: {
                "description": "Bad request, missing or invalid parameters.",
                "content": {
                    "application/json": {
                        "example": {
                            "error": "Invalid access token or user not authorized."
                        },
                    }
                },
            },
        },
    )
    def get(self, request):
        return TiktokAuthHandler().tiktok_auth_verify(request)


class TikTokUnauthorizeView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_AUTH],
        operation_id="tt_creator_unauthorize",
        summary="Unauthorize TikTok Creator",
        description="Remove TikTok authorization for a creator, allowing them to re-authorize with a different account.",
        parameters=[
            OpenApiParameter(
                name="discord_id",
                description="Discord ID of the user to unauthorize.",
                type=OpenApiTypes.STR,
                required=True,
            )
        ],
        responses={
            200: {
                "description": "Successfully unauthorized. Returns auth link for re-authorization.",
                "content": {
                    "application/json": {
                        "example": {
                            "success": True,
                            "message": "Successfully unauthorized. Use this link to re-authorize.",
                            "data": "https://services.tiktokshops.us/open/authorize?app_key=..."
                        },
                    }
                },
            },
            400: {
                "description": "Bad request, missing discord_id parameter.",
            },
            500: {
                "description": "Internal server error.",
            },
        },
    )
    def delete(self, request):
        return TiktokAuthHandler().tiktok_unauthorize(request)
