from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import SellerAPI
from tiktok.serializers.collaborations import TargetCollaborationSearchSerializer, CreateTargetCollaborationSerializer
from tiktok.services.user import UserService
from tiktok.commons import prepare_creator_auth_link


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
            
            # Extract search parameters with defaults
            creator_accept_status = serializer.validated_data.get("creator_accept_status", "ALL")
            free_sample_setting = serializer.validated_data.get("free_sample_setting", "ALL")
            search_param = serializer.validated_data.get("search_param")
            creator_user_id = serializer.validated_data.get("creator_user_id")
            collaboration_status = serializer.validated_data.get("collaboration_status", "ONGOING")
            
            # Call the TikTok API
            result = self.seller_api.search_target_collaborations(
                discord_id=discord_id,
                creator_accept_status=creator_accept_status,
                free_sample_setting=free_sample_setting,
                search_param=search_param,
                creator_user_id=creator_user_id,
                collaboration_status=collaboration_status
            )

            # Extract collaboration IDs for logging and response
            collaboration_ids = []
            collaboration_count = 0

            if result and isinstance(result, list):
                for collaboration in result:
                    if isinstance(collaboration, dict) and 'id' in collaboration:
                        collaboration_ids.append(collaboration['id'])
                        collaboration_count += 1

            logger.info(f"Successfully searched target collaborations for user {discord_id}")
            logger.info(f"Found {collaboration_count} target collaborations with IDs: {collaboration_ids}")

            # Prepare response data with extracted IDs
            response_data = {
                "collaborations": result,
                "collaboration_ids": collaboration_ids,
                "total_found": collaboration_count
            }

            return self.success_response(
                data=response_data,
                message=f"Target collaborations retrieved successfully. Found {collaboration_count} collaborations with IDs: {', '.join(collaboration_ids) if collaboration_ids else 'None'}"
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

    def create_target_collaboration(self, request):
        """
        Create a target collaboration for a TikTok seller.

        Args:
            request: HTTP request containing collaboration data

        Returns:
            Response with created collaboration ID or error
        """
        try:
            serializer = CreateTargetCollaborationSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )

            discord_id = serializer.validated_data.get("discord_id")
            name = serializer.validated_data.get("name", "test")
            message = serializer.validated_data.get("message", "message")
            end_time = serializer.validated_data.get("end_time")
            products = serializer.validated_data.get("products", [])
            creator_user_ids = serializer.validated_data.get("creator_user_ids", [])
            seller_contact_info = serializer.validated_data.get("seller_contact_info")
            free_sample_rule = serializer.validated_data.get("free_sample_rule")

            # Call the TikTok API
            result = self.seller_api.create_target_collaboration(
                discord_id=discord_id,
                name=name,
                message=message,
                end_time=end_time,
                products=products,
                creator_user_ids=creator_user_ids,
                seller_contact_info=seller_contact_info,
                free_sample_rule=free_sample_rule
            )

            # Extract target collaboration ID from response
            collaboration_id = None
            conflicts = []

            if result and result.get("data"):
                data = result.get("data")
                if data.get("target_collaboration"):
                    collaboration_id = data["target_collaboration"].get("id")
                if data.get("target_collaboration_conflicts"):
                    conflicts = data["target_collaboration_conflicts"]

            logger.info(f"Successfully created target collaboration for user {discord_id}")
            logger.info(f"Created collaboration ID: {collaboration_id}")
            if conflicts:
                logger.warning(f"Collaboration conflicts: {conflicts}")

            # Prepare response data with extracted ID
            response_data = {
                "collaboration_id": collaboration_id,
                "conflicts": conflicts,
                "full_response": result
            }

            conflict_message = f" with {len(conflicts)} conflicts" if conflicts else ""

            return self.success_response(
                data=response_data,
                message=f"Target collaboration created successfully. ID: {collaboration_id}{conflict_message}"
            )

        except ValidationError as e:
            logger.error(f"Validation error in create_target_collaboration: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"validation_error": str(e)},
            )
        except Exception as e:
            logger.error(f"Error in create_target_collaboration: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )
