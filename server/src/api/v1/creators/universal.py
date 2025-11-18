"""
Universal Creator API Endpoints

Provides platform-agnostic creator identification and management.
"""

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiResponse
from core.responses import Response
from core.logger import logger
from tiktok.services.universal_creator import UniversalCreatorService


class IdentifyCreatorView(APIView):
    """
    Identify a creator from various types of identifiers.
    Works with Discord IDs, share tokens, TikTok creator IDs, emails, etc.
    """
    permission_classes = [AllowAny]
    
    @extend_schema(
        summary="🔍 Identify Creator",
        description="""
        Identify a creator using various types of identifiers:
        - Discord ID (numeric)
        - Share token (8-character code)
        - TikTok creator ID
        - Email address
        - Creator UUID
        
        The system automatically detects the identifier type or you can specify it.
        """,
        parameters=[
            OpenApiParameter(
                name="identifier",
                description="Creator identifier (Discord ID, token, email, etc.)",
                required=True,
                type=str
            ),
            OpenApiParameter(
                name="platform",
                description="Platform hint (discord, telegram, token, email, tiktok, auto)",
                required=False,
                type=str,
                default="auto"
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="✅ Creator identified successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "creator_uuid": "123e4567-e89b-12d3-a456-426614174000",
                            "creator_name": "John Creator",
                            "tiktok_creator_id": "7123456789",
                            "discord_id": "123456789012345678",
                            "origin_platform": "discord",
                            "is_active": True,
                            "created_at": "2024-01-15T10:30:00Z"
                        },
                        "message": "Creator identified successfully"
                    }
                }
            ),
            404: OpenApiResponse(
                description="❌ Creator not found",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {"identifier": "Creator not found"},
                        "message": "No creator found with the provided identifier"
                    }
                }
            ),
        },
    )
    def get(self, request):
        """Identify a creator from various identifiers."""
        try:
            identifier = request.GET.get('identifier')
            platform = request.GET.get('platform', 'auto')
            
            if not identifier:
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors={"identifier": "Identifier is required"},
                    message="Please provide an identifier parameter"
                )
            
            # Use universal creator service
            creator_service = UniversalCreatorService()
            creator = creator_service.identify_creator(identifier, platform)
            
            if not creator:
                return Response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    errors={"identifier": "Creator not found"},
                    message="No creator found with the provided identifier"
                )
            
            # Return creator data
            creator_data = {
                "creator_uuid": str(creator.creator_uuid),
                "creator_name": creator.creator_name,
                "creator_username": creator.creator_username,
                "tiktok_creator_id": creator.tiktok_creator_id,
                "discord_id": creator.discord_id,
                "telegram_id": creator.telegram_id,
                "whatsapp_id": creator.whatsapp_id,
                "email": creator.email,
                "origin_platform": creator.origin_platform,
                "is_active": creator.is_active,
                "created_at": creator.created_at.isoformat(),
                "primary_identifier": creator.primary_identifier
            }
            
            return Response(
                success=True,
                status_code=status.HTTP_200_OK,
                data=creator_data,
                message="Creator identified successfully"
            )
            
        except Exception as e:
            logger.error(f"❌ Error identifying creator: {e}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="Failed to identify creator"
            )


class GenerateShareLinkView(APIView):
    """
    Generate a shareable link for a creator that works across all platforms.
    """
    permission_classes = [AllowAny]
    
    @extend_schema(
        summary="🔗 Generate Shareable Link",
        description="""
        Generate a platform-agnostic shareable link for a creator.
        The link contains a unique token that can be used to identify the creator
        on any platform without requiring Discord ID or other platform-specific identifiers.
        """,
        parameters=[
            OpenApiParameter(
                name="creator_identifier",
                description="Creator identifier (Discord ID, TikTok creator ID, UUID, etc.)",
                required=True,
                type=str
            ),
            OpenApiParameter(
                name="expires_days",
                description="Days until link expires (optional, default: never expires)",
                required=False,
                type=int
            ),
            OpenApiParameter(
                name="max_uses",
                description="Maximum number of uses (optional, default: unlimited)",
                required=False,
                type=int
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="✅ Shareable link generated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "shareable_url": "https://your-domain.com/creator/ABC123XY",
                            "token": "ABC123XY",
                            "creator_name": "John Creator",
                            "expires_at": "2024-02-15T10:30:00Z",
                            "max_uses": 100,
                            "current_uses": 0
                        },
                        "message": "Shareable link generated successfully"
                    }
                }
            ),
            404: OpenApiResponse(
                description="❌ Creator not found",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {"creator": "Creator not found"},
                        "message": "No creator found with the provided identifier"
                    }
                }
            ),
        },
    )
    def post(self, request):
        """Generate a shareable link for a creator."""
        try:
            creator_identifier = request.data.get('creator_identifier')
            expires_days = request.data.get('expires_days')
            max_uses = request.data.get('max_uses')
            
            if not creator_identifier:
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors={"creator_identifier": "Creator identifier is required"},
                    message="Please provide a creator_identifier"
                )
            
            # Find creator
            creator_service = UniversalCreatorService()
            creator = creator_service.identify_creator(creator_identifier)
            
            if not creator:
                return Response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    errors={"creator": "Creator not found"},
                    message="No creator found with the provided identifier"
                )
            
            # Generate shareable link
            shareable_url = creator_service.generate_shareable_link(
                creator=creator,
                expires_days=expires_days,
                max_uses=max_uses
            )
            
            # Get token details
            from tiktok.models.creator_share_token import CreatorShareToken
            token = CreatorShareToken.objects.filter(
                tiktok_creator_id=creator.tiktok_creator_id
            ).order_by('-created_at').first()
            
            response_data = {
                "shareable_url": shareable_url,
                "token": token.token if token else None,
                "creator_name": creator.creator_name,
                "expires_at": token.expires_at.isoformat() if token and token.expires_at else None,
                "max_uses": token.max_uses if token else None,
                "current_uses": token.current_uses if token else 0
            }
            
            return Response(
                success=True,
                status_code=status.HTTP_200_OK,
                data=response_data,
                message="Shareable link generated successfully"
            )
            
        except Exception as e:
            logger.error(f"❌ Error generating shareable link: {e}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="Failed to generate shareable link"
            )
