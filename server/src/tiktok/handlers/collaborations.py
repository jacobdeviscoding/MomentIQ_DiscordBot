from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import SellerAPI
from ..serializers.collaborations import TargetCollaborationSearchSerializer
from ..services.user import UserService
from ..commons import prepare_creator_auth_link


class TargetCollaborationHandler(ResponseMixin):
    def __init__(self) -> None:
        self.seller_api = SellerAPI()

    def search_target_collaborations(self, request):
        """
        Search target collaborations for a TikTok seller.
        
        Args:
            request: HTTP request containing search parameters
            
        Returns:
            Response with target collaborations data or error
        """
        try:
            serializer = TargetCollaborationSearchSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )
            
            discord_id = serializer.validated_data.get("discord_id")
            
            # Check if user exists and is authenticated
            if not UserService().check_if_user_exists(discord_id):
                return self.success_response(
                    data=prepare_creator_auth_link(discord_id),
                    message="Please Auth the creator with TikTok App first.",
                )
            
            # Extract search parameters with defaults
            creator_accept_status = serializer.validated_data.get("creator_accept_status", "ALL")
            free_sample_setting = serializer.validated_data.get("free_sample_setting", "ALL")
            search_param = serializer.validated_data.get("search_param")
            creator_user_id = serializer.validated_data.get("creator_user_id")
            collaboration_status = serializer.validated_data.get("collaboration_status", "ONGOING")
            page_size = serializer.validated_data.get("page_size", 20)
            page_token = serializer.validated_data.get("page_token")
            
            # Call the TikTok API
            result = self.seller_api.search_target_collaborations(
                discord_id=discord_id,
                creator_accept_status=creator_accept_status,
                free_sample_setting=free_sample_setting,
                search_param=search_param,
                creator_user_id=creator_user_id,
                collaboration_status=collaboration_status,
                page_size=page_size,
                page_token=page_token
            )
            
            logger.info(f"Successfully searched target collaborations for user {discord_id}")
            
            return self.success_response(
                data=result,
                message="Target collaborations retrieved successfully."
            )
            
        except ValidationError as e:
            logger.error(f"Validation error in search_target_collaborations: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"validation_error": str(e)},
            )
        except Exception as e:
            logger.error(f"Error in search_target_collaborations: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )
