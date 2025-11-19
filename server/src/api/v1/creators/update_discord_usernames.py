"""
API endpoint to update Discord usernames for creators.
"""
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from core.responses import Response
from core.logger import logger
from core.constants import CREATORS
from tiktok.services.discord_username import DiscordUsernameService


class UpdateDiscordUsernamesView(APIView):
    """
    API endpoint to update Discord usernames for TTCreator records.
    
    This endpoint fetches Discord usernames from the Discord API and updates
    the discord_username field in TTCreator records.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[CREATORS],
        summary="Update Discord usernames for creators",
        description="""
        Update Discord usernames for creators by fetching them from Discord API.
        
        Can update all creators or a specific creator by Discord ID.
        
        Returns:
        - Update results including counts of updated, skipped, and error records
        """,
        parameters=[
            OpenApiParameter(
                name="discord_id",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description="Optional: Discord ID to update specific creator only",
                required=False
            )
        ],
        responses={
            200: {
                "type": "object",
                "properties": {
                    "success": {"type": "boolean"},
                    "message": {"type": "string"},
                    "data": {
                        "type": "object",
                        "properties": {
                            "total_creators": {"type": "integer"},
                            "updated_count": {"type": "integer"},
                            "skipped_count": {"type": "integer"},
                            "error_count": {"type": "integer"}
                        }
                    }
                }
            }
        }
    )
    def post(self, request):
        """Update Discord usernames for creators."""
        try:
            discord_id = request.query_params.get('discord_id')
            discord_service = DiscordUsernameService()
            
            if discord_id:
                # Update specific creator
                logger.info(f"Updating Discord username for Discord ID: {discord_id}")
                success = discord_service.update_creator_discord_username_by_discord_id(discord_id)
                
                if success:
                    return Response(
                        message=f"Successfully updated Discord username for Discord ID: {discord_id}",
                        data={
                            "total_creators": 1,
                            "updated_count": 1,
                            "skipped_count": 0,
                            "error_count": 0
                        },
                        success=True
                    )
                else:
                    return Response(
                        message=f"No update needed for Discord ID: {discord_id}",
                        data={
                            "total_creators": 1,
                            "updated_count": 0,
                            "skipped_count": 1,
                            "error_count": 0
                        },
                        success=True
                    )
            else:
                # Update all creators
                logger.info("Starting bulk Discord username update for all creators")
                results = discord_service.update_all_creators_discord_usernames()
                
                return Response(
                    message=f"Discord username update completed. Updated: {results['updated_count']}, Skipped: {results['skipped_count']}, Errors: {results['error_count']}",
                    data=results,
                    success=True
                )

        except Exception as e:
            logger.error(f"Error updating Discord usernames: {e}")
            return Response(
                message="Failed to update Discord usernames",
                errors={"error": str(e)},
                success=False,
                status_code=500
            )
