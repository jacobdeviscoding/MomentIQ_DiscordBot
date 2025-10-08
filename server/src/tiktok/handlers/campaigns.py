from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import PartnerAPI, CampaignStatus
from tiktok.serializers.campaigns import CampaignSearchSerializer
from tiktok.services.user import UserService
from tiktok.services.partner import PartnerService
from tiktok.commons import prepare_creator_auth_link


class CampaignHandler(ResponseMixin):
    def __init__(self) -> None:
        self.partner_api = PartnerAPI()
        self.partner_service = PartnerService()

    def get_campaigns(self, request):
        """
        Get campaigns for a TikTok affiliate partner.

        Args:
            request: HTTP request containing search parameters

        Returns:
            Response with campaigns data or error
        """
        logger.info(f"🎯 CampaignHandler.get_campaigns called with request data: {request.data}")

        try:
            serializer = CampaignSearchSerializer(data=request.data)
            if not serializer.is_valid():
                logger.error(f"❌ Serializer validation failed: {serializer.errors}")
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )

            # Extract search parameters with defaults
            page_token = serializer.validated_data.get("page_token")
            campaign_type = serializer.validated_data.get("campaign_type", "MY_CAMPAIGNS")
            query_type_filter = serializer.validated_data.get("query_type_filter", "DEFAULT")
            page_size = serializer.validated_data.get("page_size", 50)
            status_filter = serializer.validated_data.get("status")

            logger.info(f"📋 Extracted parameters: campaign_type={campaign_type}, query_type_filter={query_type_filter}, status_filter={status_filter}, page_size={page_size}, page_token={page_token}")

            # Convert status string to CampaignStatus enum if provided
            campaign_status = None
            if status_filter:
                try:
                    campaign_status = CampaignStatus(status_filter)
                    logger.info(f"✅ Status filter converted to enum: {campaign_status}")
                except ValueError as status_error:
                    logger.error(f"❌ Invalid status value '{status_filter}': {status_error}")
                    return Response(
                        success=False,
                        status_code=status.HTTP_400_BAD_REQUEST,
                        message=f"Invalid status value. Must be one of: {', '.join([s.value for s in CampaignStatus])}"
                    )

            logger.info(f"🚀 Calling PartnerAPI.get_campaigns with parameters...")

            # Call the TikTok API (category_asset_cipher will be handled automatically from DB)
            try:
                result = self.partner_api.get_campaigns(
                    campaign_type=campaign_type,
                    query_type_filter=query_type_filter,
                    status=campaign_status
                )
                logger.info(f"✅ PartnerAPI.get_campaigns returned successfully")
                logger.info(f"📊 Result type: {type(result)}, Length: {len(result) if result else 'None'}")

            except Exception as api_error:
                logger.error(f"❌ PartnerAPI.get_campaigns failed: {type(api_error).__name__}: {str(api_error)}")
                # Log additional context for debugging
                logger.error(f"🔍 API call context - campaign_type: {campaign_type}, query_type_filter: {query_type_filter}, status: {campaign_status}")
                import traceback
                logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
                raise  # Re-raise to be caught by outer exception handler

            # Extract campaign IDs for logging and response
            campaign_ids = []
            campaign_count = 0

            if result and isinstance(result, list):
                logger.info(f"📊 Processing {len(result)} campaigns from API response")
                for i, campaign in enumerate(result):
                    if isinstance(campaign, dict):
                        campaign_id = campaign.get('id')
                        if campaign_id:
                            campaign_ids.append(campaign_id)
                            campaign_count += 1
                        else:
                            logger.warning(f"⚠️ Campaign at index {i} missing 'id' field: {campaign}")
                    else:
                        logger.warning(f"⚠️ Campaign at index {i} is not a dict: {type(campaign)} - {campaign}")
            else:
                logger.warning(f"⚠️ Unexpected result format: {type(result)} - {result}")

            logger.info(f"🎉 Successfully retrieved campaigns for partner")
            logger.info(f"📊 Found {campaign_count} campaigns with IDs: {campaign_ids}")

            # Save campaigns to database
            logger.info(f"💾 Saving {campaign_count} campaigns to database...")
            from tiktok.services.campaigns import CampaignService
            campaign_service = CampaignService()

            save_result = campaign_service.save_campaigns_from_api(
                campaigns_data=result if isinstance(result, list) else [],
                campaign_type=campaign_type
            )

            logger.info(f"💾 Database save result: {save_result}")

            # Prepare response data with extracted IDs and save results
            response_data = {
                "campaigns": result,  # Complete TikTok API response
                "campaign_ids": campaign_ids,  # Extracted IDs for convenience
                "total_found": campaign_count,
                "database_save_result": save_result  # Results of saving to database
            }

            return self.success_response(
                data=response_data,
                message=f"Campaigns retrieved and saved successfully. Found {campaign_count} campaigns. Database: {save_result['saved_count']} new, {save_result['updated_count']} updated."
            )

        except ValidationError as e:
            logger.error(f"❌ Validation error in get_campaigns: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"validation_error": str(e)},
            )
        except Exception as e:
            logger.error(f"❌ Unexpected error in get_campaigns handler: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )
