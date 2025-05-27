from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from tiktok.handlers.auth.creator import TiktokAuthHandler
from core.constants import TIKTOK_AUTH


class TikTokCallBackView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(exclude=False)
    @extend_schema(
        tags=[TIKTOK_AUTH],
        operation_id="tt_creator_auth",
        summary="Callback URL for TikTok Creator authorization",
        description="This endpoint is called by TikTok after the user authorizes the app. It handles the callback and retrieves the access token.",
        parameters=[
            OpenApiParameter(
                name="state",
                description="State parameter to maintain state between the request and callback.",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
            ),
            OpenApiParameter(
                name="code",
                description="Authorization code received from TikTok after user authorization.",
                type=OpenApiTypes.STR,
            ),
        ],
        responses={
            200: {
                "description": "Successful authorization and token retrieval.",
                "content": {
                    "text/html": {
                        "example": "<html><body><h1>Success</h1></body></html>",
                    }
                },
            },
            400: {
                "description": "Bad request, missing parameters.",
                "content": {
                    "application/json": {
                        "example": {"error": "code or state not provided"},
                    }
                },
            },
        },
    )
    def post(self, request):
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
