from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import CreatorAPI
from tiktok.serializers.sample_applications import SampleApplicationSearchSerializer, SampleApplicationResponseSerializer
from tiktok.services.user import UserService
from tiktok.services.sample_applications import SampleApplicationService
from tiktok.commons import prepare_creator_auth_link


class SampleApplicationHandler(ResponseMixin):
    def __init__(self) -> None:
        self.creator_api = CreatorAPI()
        self.sample_app_service = SampleApplicationService()

    def search_sample_applications(self, request):
        """
        Search sample applications for a TikTok creator.
        
        Args:
            request: HTTP request containing discord_id and optional application_statuses
            
        Returns:
            Response containing sample applications data
        """
        try:
            serializer = SampleApplicationSearchSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )
            
            discord_id = serializer.validated_data.get("discord_id")
            application_statuses = serializer.validated_data.get("application_statuses")

            # Check if user exists and is authenticated
            if not UserService().check_if_user_exists(discord_id):
                return self.success_response(
                    data=prepare_creator_auth_link(discord_id),
                    message="Please Auth the creator with TikTok App first.",
                )

            # Call the API to search sample applications
            sample_applications_data = self.creator_api.search_sample_applications(
                discord_id=discord_id,
                application_statuses=application_statuses
            )

            # Save sample applications to database and detect NEW ones
            try:
                sample_applications_list = sample_applications_data.get('sample_applications', [])
                save_result = self.sample_app_service.save_sample_applications(
                    discord_id=discord_id,
                    sample_applications_data=sample_applications_list
                )

                # Log the results with NEW applications info
                saved_count = save_result.get('saved_count', 0)
                new_count = save_result.get('new_count', 0)
                new_app_ids = save_result.get('new_application_ids', [])
                new_product_ids = save_result.get('new_product_ids', [])
                is_first_time = save_result.get('is_first_time', False)

                logger.info(f"Saved {saved_count} sample applications to database for creator {discord_id}")

                if is_first_time:
                    logger.info(f"🏁 FIRST TIME SYNC: Established baseline with {saved_count} applications")
                elif new_count > 0:
                    logger.info(f"🎉 DETECTED {new_count} NEW sample applications!")
                    logger.info(f"🆔 NEW Application IDs: {new_app_ids}")
                    logger.info(f"🛍️ NEW Product IDs: {new_product_ids}")
                    logger.info(f"💾 NEW applications saved to NewSampleApplication model for notifications")
                else:
                    logger.info(f"✅ No new applications detected in this sync")

            except Exception as e:
                logger.error(f"Error saving sample applications to database: {e}")
                # Continue with API response even if database save fails

            # Serialize the response
            response_serializer = SampleApplicationResponseSerializer(data=sample_applications_data)
            if response_serializer.is_valid():
                return self.success_response(
                    data=response_serializer.validated_data,
                    message="Successfully retrieved and saved sample applications."
                )
            else:
                logger.error(f"Response serialization error: {response_serializer.errors}")
                return self.success_response(
                    data=sample_applications_data,
                    message="Successfully retrieved and saved sample applications (raw data)."
                )

        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            return self.failure_response(
                status=status.HTTP_400_BAD_REQUEST,
                message=str(e),
            )
        except Exception as e:
            logger.error(f"Error searching sample applications: {e}")
            return self.failure_response(
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message="Failed to search sample applications.",
            )
