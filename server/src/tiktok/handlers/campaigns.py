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

            # Call the TikTok API (category_asset_cipher will be handled automatically from DB)
            try:
                result = self.partner_api.get_campaigns(
                    campaign_type=campaign_type,
                    query_type_filter=query_type_filter,
                    status=campaign_status
                )

            except Exception as api_error:
                logger.error(f"❌ PartnerAPI.get_campaigns failed: {type(api_error).__name__}: {str(api_error)}")
                # Log additional context for debugging
                logger.error(f"🔍 API call context - campaign_type: {campaign_type}, query_type_filter: {query_type_filter}, status: {campaign_status}")
                import traceback
                logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
                raise  # Re-raise to be caught by outer exception handler

            # Extract campaign IDs for response
            campaign_ids = []
            campaign_count = 0

            if result and isinstance(result, list):
                for i, campaign in enumerate(result):
                    if isinstance(campaign, dict):
                        campaign_id = campaign.get('id')
                        if campaign_id:
                            campaign_ids.append(campaign_id)
                            campaign_count += 1
                        else:
                            logger.warning(f"⚠️ Campaign at index {i} missing 'id' field")
                    else:
                        logger.warning(f"⚠️ Campaign at index {i} is not a dict: {type(campaign)}")
            else:
                logger.warning(f"⚠️ Unexpected result format: {type(result)}")

            # Save campaigns to database
            from tiktok.services.campaigns import CampaignService
            campaign_service = CampaignService()

            save_result = campaign_service.save_campaigns_from_api(
                campaigns_data=result if isinstance(result, list) else [],
                campaign_type=campaign_type
            )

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

    def get_campaign_products(self, request):
        """
        Get products for a specific TikTok affiliate partner campaign.

        Query Parameters:
        - campaign_id (required): The campaign ID to get products for
        - product_name (optional): Filter by product name
        - product_id (optional): Filter by product ID
        - shop_name (optional): Filter by shop name
        - review_status (optional): Filter by review status (PENDING, APPROVED, REJECTED)
        - category_id (optional): Filter by category ID
        """
        try:
            # Get campaign_id from query parameters
            campaign_id = request.query_params.get('campaign_id')
            if not campaign_id:
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors={"campaign_id": "Campaign ID is required"},
                )

            # Get optional filter parameters
            product_name = request.query_params.get('product_name')
            product_id = request.query_params.get('product_id')
            shop_name = request.query_params.get('shop_name')
            review_status = request.query_params.get('review_status')
            category_id = request.query_params.get('category_id')

            # Validate review_status if provided
            valid_review_statuses = ['PENDING', 'APPROVED', 'REJECTED']
            if review_status and review_status not in valid_review_statuses:
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors={"review_status": f"Invalid review status. Must be one of: {', '.join(valid_review_statuses)}"},
                )

            # Call the TikTok API
            try:
                result = self.partner_api.get_campaign_products(
                    campaign_id=campaign_id,
                    product_name=product_name,
                    product_id=product_id,
                    shop_name=shop_name,
                    review_status=review_status,
                    category_id=category_id
                )

            except Exception as api_error:
                logger.error(f"❌ PartnerAPI.get_campaign_products failed: {type(api_error).__name__}: {str(api_error)}")
                logger.error(f"🔍 API call context - campaign_id: {campaign_id}, filters: product_name={product_name}, product_id={product_id}, shop_name={shop_name}, review_status={review_status}, category_id={category_id}")
                import traceback
                logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
                raise  # Re-raise to be caught by outer exception handler

            # Extract product IDs for response
            product_ids = []
            product_count = 0

            if result and isinstance(result, list):
                for i, product in enumerate(result):
                    if isinstance(product, dict):
                        product_id = product.get('id')
                        if product_id:
                            product_ids.append(product_id)
                            product_count += 1
                        else:
                            logger.warning(f"⚠️ Product at index {i} missing 'id' field")
                    else:
                        logger.warning(f"⚠️ Product at index {i} is not a dict: {type(product)}")
            else:
                logger.warning(f"⚠️ Unexpected result format: {type(result)}")

            # Prepare response data with extracted IDs
            response_data = {
                "products": result,  # Complete TikTok API response
                "product_ids": product_ids,  # Extracted IDs for convenience
                "total_found": product_count,
                "campaign_id": campaign_id,  # Include campaign_id in response
                "filters_applied": {
                    "product_name": product_name,
                    "product_id": product_id,
                    "shop_name": shop_name,
                    "review_status": review_status,
                    "category_id": category_id
                }
            }

            return self.success_response(
                data=response_data,
                message=f"Campaign products retrieved successfully. Found {product_count} products for campaign {campaign_id}."
            )

        except ValidationError as e:
            logger.error(f"❌ Validation error in get_campaign_products: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"validation_error": str(e)},
            )
        except Exception as e:
            logger.error(f"❌ Unexpected error in get_campaign_products handler: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def sync_all_campaign_products(self, request):
        """
        Fetch and save products for all campaigns in the database.

        This method will:
        1. Get all campaign IDs from the database
        2. Call the TikTok API for each campaign to get its products
        3. Save all products to the database
        """
        try:
            from tiktok.services.campaign_products import CampaignProductService

            campaign_product_service = CampaignProductService()

            # Fetch and save products for all campaigns
            result = campaign_product_service.fetch_and_save_all_campaign_products()

            # Prepare response data
            response_data = {
                "sync_result": result,
                "summary": {
                    "total_campaigns_processed": result["total_campaigns"],
                    "successful_campaigns": result["successful_campaigns"],
                    "failed_campaigns": result["failed_campaigns"],
                    "total_products_saved": result["total_products_saved"],
                    "total_products_updated": result["total_products_updated"],
                    "success_rate": f"{(result['successful_campaigns'] / result['total_campaigns'] * 100):.1f}%" if result['total_campaigns'] > 0 else "0%"
                }
            }

            return self.success_response(
                data=response_data,
                message=f"Campaign products sync completed. Processed {result['total_campaigns']} campaigns, saved {result['total_products_saved']} new products, updated {result['total_products_updated']} existing products."
            )

        except Exception as e:
            logger.error(f"❌ Unexpected error in sync_all_campaign_products handler: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )
