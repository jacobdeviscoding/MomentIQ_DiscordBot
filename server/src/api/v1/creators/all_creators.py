"""
All Creators API Endpoint

Provides endpoint to fetch all TikTok creators information.
"""

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework import status
from django.db.models import Count, Q
from drf_spectacular.utils import extend_schema, OpenApiResponse
from core.responses import Response
from core.logger import logger
from core.constants import CREATORS
from tiktok.models import TTCreator


class GetAllCreatorsView(APIView):
    """
    Get all TikTok creators information including total count.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        summary="📋 Get All Creators",
        description="""
        Fetch all TikTok creators information from the TTCreator table.

        Returns:
        - Total creator count
        - List of all creators with:
          - Discord ID
          - Discord username (fetched from Discord API)
          - Creator username (TikTok username)
          - Display name (TikTok display name from user.info.basic API)
          - Creator user ID (TikTok user ID)
          - Open ID (TikTok Open ID from token exchange)
          - Products Substituted (total count of successful product substitutions)
          - GMV Generated (total Gross Merchandise Value generated)
          - Referrals (number of completed referrals made by this creator)
          - Created/Updated timestamps
        """,
        responses={
            200: OpenApiResponse(
                description="Successfully retrieved all creators",
                response={
                    "type": "object",
                    "properties": {
                        "success": {"type": "boolean"},
                        "message": {"type": "string"},
                        "data": {
                            "type": "object",
                            "properties": {
                                "total_count": {"type": "integer"},
                                "creators": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "integer"},
                                            "discord_id": {"type": "string"},
                                            "discord_username": {"type": "string"},
                                            "creator_username": {"type": "string"},
                                            "display_name": {"type": "string"},
                                            "creator_user_id": {"type": "string"},
                                            "open_id": {"type": "string"},
                                            "products_substituted": {"type": "integer"},
                                            "gmv_generated": {"type": "number", "format": "decimal"},
                                            "referrals": {"type": "integer"},
                                            "created_at": {"type": "string", "format": "date-time"},
                                            "updated_at": {"type": "string", "format": "date-time"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            ),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=[CREATORS]
    )
    def get(self, request):
        """Get all TikTok creators information."""
        try:
            # Fetch all creators with related discord user info and referral counts
            creators = TTCreator.objects.select_related('discord_id').annotate(
                referral_count=Count(
                    'referrals_made',
                    filter=Q(referrals_made__status='completed')
                )
            ).all()

            # Get total count
            total_count = creators.count()

            # Prepare creators data
            creators_data = []
            for creator in creators:
                creator_data = {
                    "id": creator.id,
                    "discord_id": creator.discord_id.discord_id if creator.discord_id else None,
                    "discord_username": creator.discord_username,
                    "creator_username": creator.username,
                    "display_name": creator.display_name,
                    "creator_user_id": creator.creator_user_id,
                    "open_id": creator.open_id,
                    "products_substituted": creator.products_substituted,
                    "gmv_generated": float(creator.gmv_generated) if creator.gmv_generated else 0.0,
                    "referrals": creator.referral_count,
                    "created_at": creator.created_at.isoformat() if creator.created_at else None,
                    "updated_at": creator.updated_at.isoformat() if creator.updated_at else None,
                }
                creators_data.append(creator_data)

            logger.info(f"Successfully retrieved {total_count} creators")

            return Response(
                success=True,
                status_code=status.HTTP_200_OK,
                data={
                    "total_count": total_count,
                    "creators": creators_data
                },
                message=f"Successfully retrieved {total_count} creators"
            )
            
        except Exception as e:
            logger.error(f"Error retrieving all creators: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="Failed to retrieve creators information"
            )
