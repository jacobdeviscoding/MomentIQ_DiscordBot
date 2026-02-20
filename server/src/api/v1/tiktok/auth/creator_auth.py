from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from tiktok.handlers.auth.creator import TiktokAuthHandler
from tiktok.handlers.auth.discord_oauth import DiscordOAuthHandler
from core.constants import TIKTOK_AUTH


class TikTokAuthStartView(APIView):
    """
    Entry point for TikTok authorization.
    Generates a unique code and redirects to TikTok auth.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_AUTH],
        operation_id="tt_auth_start",
        summary="Start TikTok Authorization",
        description="Generates a unique 5-digit code and redirects to TikTok authorization. Share this link on any platform. Supports referral tracking via 'ref' parameter.",
        parameters=[
            OpenApiParameter(
                name="platform",
                description="Platform where user is coming from (discord, telegram, web, other)",
                type=OpenApiTypes.STR,
                required=False,
            ),
            OpenApiParameter(
                name="ref",
                description="Referrer's creator_user_id for referral tracking. Example: ?ref=7123456789012345678",
                type=OpenApiTypes.STR,
                required=False,
            )
        ],
        responses={
            302: {"description": "Redirects to TikTok authorization page"},
        },
    )
    def get(self, request):
        return TiktokAuthHandler().tiktok_auth_start(request)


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
                "description": "Returns auth link for un-authorization.",
                "content": {
                    "application/json": {
                        "example": {
                            "success": True,
                            "message": "Use this link to un-authorize.",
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


class TikTokLinkCodeView(APIView):
    """
    Link a Discord account to a TikTok authorization using a 5-digit code.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_AUTH],
        operation_id="tt_link_code",
        summary="Link Discord to TikTok using code",
        description="Links a Discord account to a TikTok authorization using the 5-digit code shown after TikTok auth.",
        parameters=[
            OpenApiParameter(
                name="code",
                description="5-digit authorization code",
                type=OpenApiTypes.STR,
                required=True,
            ),
            OpenApiParameter(
                name="discord_id",
                description="Discord ID of the user to link",
                type=OpenApiTypes.STR,
                required=True,
            )
        ],
        responses={
            200: {
                "description": "Successfully linked Discord to TikTok.",
                "content": {
                    "application/json": {
                        "example": {
                            "success": True,
                            "message": "Successfully linked TikTok account @username to your Discord!",
                            "data": {"tiktok_username": "username"}
                        },
                    }
                },
            },
            400: {
                "description": "Invalid or expired code.",
            },
            404: {
                "description": "Code not found.",
            },
        },
    )
    def post(self, request):
        return TiktokAuthHandler().tiktok_link_code(request)


class DiscordOAuthStartView(APIView):
    """
    Start Discord OAuth2 flow to connect Discord account after TikTok auth.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_AUTH],
        operation_id="discord_oauth_start",
        summary="Start Discord OAuth2",
        description="Redirects to Discord OAuth2 to connect Discord account. Pass the TikTok auth_code as state.",
        parameters=[
            OpenApiParameter(
                name="auth_code",
                description="5-digit TikTok authorization code",
                type=OpenApiTypes.STR,
                required=True,
            )
        ],
        responses={
            302: {"description": "Redirect to Discord OAuth2"},
            400: {"description": "Missing auth_code parameter"},
        },
    )
    def get(self, request):
        return DiscordOAuthHandler().discord_oauth_start(request)


class DiscordOAuthCallbackView(APIView):
    """
    Handle Discord OAuth2 callback and link accounts.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_AUTH],
        operation_id="discord_oauth_callback",
        summary="Discord OAuth2 Callback",
        description="Handles Discord OAuth2 callback, exchanges code for token, and links TikTok account to Discord.",
        parameters=[
            OpenApiParameter(
                name="code",
                description="Discord OAuth2 authorization code",
                type=OpenApiTypes.STR,
                required=True,
            ),
            OpenApiParameter(
                name="state",
                description="TikTok auth_code passed from start",
                type=OpenApiTypes.STR,
                required=True,
            )
        ],
        responses={
            200: {"description": "HTML page showing success or failure"},
        },
    )
    def get(self, request):
        return DiscordOAuthHandler().discord_oauth_callback(request)
