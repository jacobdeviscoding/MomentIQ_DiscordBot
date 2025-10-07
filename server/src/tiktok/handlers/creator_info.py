from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from tiktok.services.tiktok_creator import CreatorAuthService
from tiktok.serializers.creator_info import CreatorInfoRequestSerializer


class CreatorInfoHandler(ResponseMixin):
    def __init__(self) -> None:
        self.creator_auth_service = CreatorAuthService()

    def get_creator_info(self, request):
        """
        Get creator information including username, discord_id, and creator_user_id.
        
        Args:
            request: HTTP request containing discord_id
            
        Returns:
            Response with creator information or error
        """
        try:
            serializer = CreatorInfoRequestSerializer(data=request.query_params)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )
            
            discord_id = serializer.validated_data.get("discord_id")
            
            # Get creator information
            creator_info = self.creator_auth_service.get_creator_info_by_discord_id(discord_id)
            
            if not creator_info:
                return self.failure_response(
                    message=f"No creator found for Discord ID: {discord_id}",
                    status=status.HTTP_404_NOT_FOUND,
                )
            
            # Mask the access token for security
            creator_info["access_token"] = creator_info["access_token"][:10] + "..." if creator_info["access_token"] else None
            
            logger.info(f"Retrieved creator info for Discord ID: {discord_id}")
            logger.info(f"Creator details - Username: {creator_info['username']}, Creator User ID: {creator_info['creator_user_id']}")
            
            return self.success_response(
                data=creator_info,
                message=f"Creator info retrieved successfully. Username: {creator_info['username']}, Creator User ID: {creator_info['creator_user_id']}"
            )
            
        except ValidationError as e:
            logger.error(f"Validation error in get_creator_info: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"validation_error": str(e)},
            )
        except Exception as e:
            logger.error(f"Error in get_creator_info: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )
