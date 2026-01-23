"""
Search Creator API Endpoint

Provides endpoint to check if a creator exists by TikTok ID or username.
Used by Clerk authentication flow to verify if a user is registered.
"""

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiResponse, OpenApiTypes
from django.db.models import Q
from django.utils import timezone
from core.responses import Response
from core.logger import logger
from core.constants import CREATORS
from tiktok.models import TTCreator


class SearchCreatorView(APIView):
    """
    Search for a creator by TikTok ID or username.
    Returns whether the creator exists in the system and their authorization status.
    """
    permission_classes = [AllowAny]
    
    @extend_schema(
        summary="🔍 Search Creator by TikTok ID or Username",
        description="""
        Check if a creator exists in the system by their TikTok ID or username.
        
        This endpoint is used by the Clerk authentication flow to:
        1. Verify if a user logging in via TikTok is already registered
        2. Check if they have valid TikTok Shop authorization
        
        **Search Priority:**
        1. First searches by `tiktok_id` (exact match on creator_user_id)
        2. Then searches by `tiktok_username` (case-insensitive match on username)
        
        **Response:**
        - `exists: true` - Creator found in database
        - `exists: false` - Creator not found
        - `has_valid_token` - Whether they have valid TikTok Shop API tokens
        """,
        parameters=[
            OpenApiParameter(
                name="tiktok_id",
                description="TikTok user ID (open_id) to search for",
                type=OpenApiTypes.STR,
                required=False,
            ),
            OpenApiParameter(
                name="tiktok_username",
                description="TikTok username to search for (case-insensitive)",
                type=OpenApiTypes.STR,
                required=False,
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="Search completed successfully",
                response={
                    "type": "object",
                    "properties": {
                        "success": {"type": "boolean"},
                        "message": {"type": "string"},
                        "data": {
                            "type": "object",
                            "properties": {
                                "exists": {"type": "boolean", "description": "Whether creator exists in database"},
                                "has_valid_token": {"type": "boolean", "description": "Whether creator has valid TikTok Shop tokens"},
                                "creator": {
                                    "type": "object",
                                    "nullable": True,
                                    "properties": {
                                        "tiktok_username": {"type": "string"},
                                        "tiktok_id": {"type": "string"},
                                        "discord_id": {"type": "string"},
                                        "discord_username": {"type": "string"},
                                    }
                                }
                            }
                        }
                    }
                }
            ),
            400: OpenApiResponse(description="Missing required parameters"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=[CREATORS]
    )
    def get(self, request):
        """Search for a creator by TikTok ID or username."""
        try:
            tiktok_id = request.query_params.get('tiktok_id')
            tiktok_username = request.query_params.get('tiktok_username')
            
            # Validate that at least one parameter is provided
            if not tiktok_id and not tiktok_username:
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors={"error": "At least one of 'tiktok_id' or 'tiktok_username' is required"},
                    message="Missing required parameters"
                )
            
            # Build query
            query = Q()
            if tiktok_id:
                query |= Q(creator_user_id=tiktok_id)
            if tiktok_username:
                query |= Q(username__iexact=tiktok_username)
            
            # Search for creator
            creator = TTCreator.objects.filter(query).select_related('discord_id').first()
            
            if not creator:
                logger.info(f"Creator not found - tiktok_id: {tiktok_id}, tiktok_username: {tiktok_username}")
                return Response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    data={
                        "exists": False,
                        "has_valid_token": False,
                        "creator": None
                    },
                    message="Creator not found"
                )
            
            # Check if token is valid
            has_valid_token = bool(
                creator.access_token and 
                creator.access_expiry_time and 
                creator.access_expiry_time > timezone.now()
            )
            
            logger.info(f"Creator found - username: {creator.username}, has_valid_token: {has_valid_token}")
            
            return Response(
                success=True,
                status_code=status.HTTP_200_OK,
                data={
                    "exists": True,
                    "has_valid_token": has_valid_token,
                    "creator": {
                        "tiktok_username": creator.username,
                        "tiktok_id": creator.creator_user_id,
                        "discord_id": creator.discord_id.discord_id if creator.discord_id else None,
                        "discord_username": creator.discord_username,
                    }
                },
                message="Creator found"
            )
            
        except Exception as e:
            logger.error(f"Error searching for creator: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="Failed to search for creator"
            )

