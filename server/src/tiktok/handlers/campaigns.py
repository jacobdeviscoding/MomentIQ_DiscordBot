from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import SellerAPI
from ..serializers.campaigns import CampaignSearchSerializer
from ..services.user import UserService
from ..services.partner import PartnerService
from ..commons import prepare_creator_auth_link


class CampaignHandler(ResponseMixin):
    def __init__(self) -> None:
        self.seller_api = SellerAPI()
        self.partner_service = PartnerService()

    def get_campaigns(self, request):
        """
        Get campaigns for a TikTok affiliate partner.
        
        Args:
            request: HTTP request containing search parameters
            
        Returns:
            Response with campaigns data or error
        """
        try:
            serializer = CampaignSearchSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )
            
            discord_id = serializer.validated_data.get("discord_id")
            
            # Extract search parameters with defaults
            page_token = serializer.validated_data.get("page_token")
            campaign_type = serializer.validated_data.get("campaign_type", "MY_CAMPAIGNS")
            query_type_filter = serializer.validated_data.get("query_type_filter", "DEFAULT")
            page_size = serializer.validated_data.get("page_size", 20)
            status_filter = serializer.validated_data.get("status")
            category_asset_cipher = serializer.validated_data.get("category_asset_cipher")

            # If no category_asset_cipher provided, try to get the first saved one
            if not category_asset_cipher:
                saved_ciphers = self.partner_service.get_category_ciphers(discord_id)
                if saved_ciphers:
                    category_asset_cipher = saved_ciphers[0]  # Use the first available cipher
                    logger.info(f"Using saved category asset cipher: {category_asset_cipher}")
            
            # Call the TikTok API
            result = self.seller_api.get_campaigns(
                discord_id=discord_id,
                page_token=page_token,
                campaign_type=campaign_type,
                query_type_filter=query_type_filter,
                page_size=page_size,
                status=status_filter,
                category_asset_cipher=category_asset_cipher
            )
            
            # Extract campaign IDs for logging and response
            campaign_ids = []
            campaign_count = 0
            
            if result and isinstance(result, list):
                for campaign in result:
                    if isinstance(campaign, dict) and 'id' in campaign:
                        campaign_ids.append(campaign['id'])
                        campaign_count += 1
            
            logger.info(f"Successfully retrieved campaigns for user {discord_id}")
            logger.info(f"Found {campaign_count} campaigns with IDs: {campaign_ids}")
            
            # Prepare response data with extracted IDs
            response_data = {
                "campaigns": result,
                "campaign_ids": campaign_ids,
                "total_found": campaign_count
            }
            
            return self.success_response(
                data=response_data,
                message=f"Campaigns retrieved successfully. Found {campaign_count} campaigns with IDs: {', '.join(campaign_ids) if campaign_ids else 'None'}"
            )
            
        except ValidationError as e:
            logger.error(f"Validation error in get_campaigns: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"validation_error": str(e)},
            )
        except Exception as e:
            logger.error(f"Error in get_campaigns: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )
