from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import PartnerAPI, CampaignStatus
from tiktok.serializers.campaigns import CampaignSearchSerializer
from tiktok.services.user import UserService
from tiktok.services.partner import PartnerService
from tiktok.services.campaign_products import CampaignProductService
from tiktok.services.campaigns import CampaignService
from tiktok.commons import prepare_creator_auth_link
from utils.api_retry import retry_tiktok_api_call, retry_tiktok_campaign_products_call, CircuitBreakerError, get_circuit_breaker_status


class CampaignHandler(ResponseMixin):
    def __init__(self) -> None:
        self.partner_api = PartnerAPI()
        self.partner_service = PartnerService()
        self.campaign_service = CampaignService()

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

            # Validate query_type_filter based on campaign_type
            if campaign_type == "EXCLUSIVE_TIKTOK_SHOP":
                valid_query_filters = ["AVAILABLE", "JOINED"]
                if query_type_filter not in valid_query_filters:
                    logger.error(f"❌ Invalid query_type_filter '{query_type_filter}' for EXCLUSIVE_TIKTOK_SHOP")
                    return Response(
                        success=False,
                        status_code=status.HTTP_400_BAD_REQUEST,
                        message=f"Invalid query_type_filter for EXCLUSIVE_TIKTOK_SHOP. Must be one of: {', '.join(valid_query_filters)}"
                    )
            elif campaign_type == "SELLER_CAMPAIGNS":
                valid_query_filters = ["MARKETPLACE", "JOINED"]
                if query_type_filter not in valid_query_filters:
                    logger.error(f"❌ Invalid query_type_filter '{query_type_filter}' for SELLER_CAMPAIGNS")
                    return Response(
                        success=False,
                        status_code=status.HTTP_400_BAD_REQUEST,
                        message=f"Invalid query_type_filter for SELLER_CAMPAIGNS. Must be one of: {', '.join(valid_query_filters)}"
                    )

            # Handle status validation based on campaign_type
            campaign_status = None
            if status_filter:
                # Special case for EXCLUSIVE_TIKTOK_SHOP campaigns
                if campaign_type == "EXCLUSIVE_TIKTOK_SHOP":
                    # For EXCLUSIVE_TIKTOK_SHOP, status can be "UNSPECIFIED"
                    if status_filter == "UNSPECIFIED":
                        campaign_status = status_filter  # Pass as string, not enum
                        logger.info(f"✅ Status filter for EXCLUSIVE_TIKTOK_SHOP: {campaign_status}")
                    else:
                        logger.error(f"❌ Invalid status value '{status_filter}' for EXCLUSIVE_TIKTOK_SHOP. Must be 'UNSPECIFIED'")
                        return Response(
                            success=False,
                            status_code=status.HTTP_400_BAD_REQUEST,
                            message=f"Invalid status value for EXCLUSIVE_TIKTOK_SHOP. Must be 'UNSPECIFIED'"
                        )
                else:
                    # For other campaign types, use the standard enum validation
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

            # Update product counts for the saved campaigns
            if campaign_ids:
                logger.info(f"🔢 Updating product counts for {len(campaign_ids)} campaigns")
                product_count_result = campaign_service.update_product_counts(campaign_ids)
                save_result["product_count_update"] = product_count_result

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
            category_id = request.query_params.get('category_id')

            # Note: review_status is automatically set to APPROVED for all requests

            # Log circuit breaker status before API call
            cb_status = get_circuit_breaker_status()
            logger.info(f"🔧 Circuit breaker status: {cb_status['state']} (failures: {cb_status['failure_count']})")

            # Call the TikTok API with specialized retry mechanism for campaign products
            try:
                result = retry_tiktok_campaign_products_call(
                    self.partner_api.get_campaign_products,
                    campaign_id=campaign_id,
                    product_name=product_name,
                    product_id=product_id,
                    shop_name=shop_name,
                    category_id=category_id
                )

            except CircuitBreakerError as cb_error:
                logger.error(f"🚨 Circuit breaker protection activated: {str(cb_error)}")
                return Response(
                    success=False,
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    message="TikTok API is temporarily unavailable due to circuit breaker protection",
                    errors={"circuit_breaker": str(cb_error)}
                )

            except Exception as api_error:
                logger.error(f"❌ PartnerAPI.get_campaign_products failed: {type(api_error).__name__}: {str(api_error)}")
                logger.error(f"🔍 API call context - campaign_id: {campaign_id}, filters: product_name={product_name}, product_id={product_id}, shop_name={shop_name}, review_status=APPROVED, category_id={category_id}")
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
                    "review_status": "APPROVED",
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

    def sync_all_campaigns(self, request):
        """
        Sync all campaigns from TikTok API.

        This method will:
        1. Delete all existing campaigns from the database
        2. Reset auto-increment sequence to start from ID 1
        3. Fetch all campaigns from multiple TikTok API sources
        4. Save the new campaigns to the database

        Query Parameters:
        - reset_sequence (optional): If 'true', resets the auto-increment sequence to start from 1

        Fetches campaigns from:
        - EXCLUSIVE_TIKTOK_SHOP campaigns with query_type_filter="JOINED" and status="UNSPECIFIED"
        - MY_CAMPAIGNS with query_type_filter="DEFAULT" and status="ONGOING"
        - SELLER_CAMPAIGNS with query_type_filter="JOINED" and status="ONGOING"
        - GS_SELLING_CAMPAIGNS with query_type_filter="DEFAULT" and status="ONGOING"
        """
        logger.info("🚀 Starting sync_all_campaigns - clearing and refreshing all campaign data")

        # Check if sequence should be reset
        reset_sequence = request.GET.get('reset_sequence', 'true').lower() == 'true'  # Default to true for campaigns

        try:
            from tiktok.models import Campaign
            from django.utils import timezone

            start_time = timezone.now()

            # Step 1: Clear existing campaigns with optional sequence reset
            logger.info("🗑️ Step 1: Clearing existing campaigns from database...")
            if reset_sequence:
                logger.info("� Using sequence reset - new campaigns will start from ID 1")
                from utils.database_helpers import clear_and_reset_tables
                deletion_stats = clear_and_reset_tables(Campaign)
                deleted_count = deletion_stats.get('tiktok_campaigns', 0)
                sequence_reset_success = True
                logger.info(f"✅ Deleted {deleted_count} existing campaigns with sequence reset")
            else:
                logger.info("🗑️ Using standard deletion - sequence will continue from last ID")
                deleted_count = Campaign.objects.count()
                Campaign.objects.all().delete()
                sequence_reset_success = False
                logger.info(f"✅ Deleted {deleted_count} existing campaigns")

            # Step 2: Fetch campaigns from multiple sources
            all_campaigns = []
            campaign_sources = [
                {
                    "campaign_type": "EXCLUSIVE_TIKTOK_SHOP",
                    "query_type_filter": "JOINED",
                    "status": "UNSPECIFIED"
                },
                {
                    "campaign_type": "MY_CAMPAIGNS",
                    "query_type_filter": "DEFAULT",
                    "status": "ONGOING"
                },
                {
                    "campaign_type": "SELLER_CAMPAIGNS",
                    "query_type_filter": "JOINED",
                    "status": "ONGOING"
                },
                {
                    "campaign_type": "GS_SELLING_CAMPAIGNS",
                    "query_type_filter": "DEFAULT",
                    "status": "ONGOING"
                }
            ]

            total_fetched = 0
            source_results = []

            for source in campaign_sources:
                logger.info(f"📥 Fetching {source['campaign_type']} campaigns...")

                try:
                    # Handle status conversion for EXCLUSIVE_TIKTOK_SHOP
                    if source['campaign_type'] == 'EXCLUSIVE_TIKTOK_SHOP':
                        api_status = source['status']  # Use "UNSPECIFIED" directly
                    else:
                        api_status = CampaignStatus(source['status'])

                    # Fetch campaigns from API
                    result = self.partner_api.get_campaigns(
                        campaign_type=source['campaign_type'],
                        query_type_filter=source['query_type_filter'],
                        status=api_status
                    )

                    # The API returns a list directly, not a dict with 'data' key
                    if result and isinstance(result, list):
                        campaigns = result
                        campaign_count = len(campaigns)
                        total_fetched += campaign_count

                        # Add campaign_type to each campaign for tracking
                        for campaign in campaigns:
                            if isinstance(campaign, dict):
                                campaign['campaign_type'] = source['campaign_type']

                        all_campaigns.extend(campaigns)

                        source_results.append({
                            "source": source['campaign_type'],
                            "count": campaign_count,
                            "status": "success"
                        })

                        logger.info(f"✅ Fetched {campaign_count} campaigns from {source['campaign_type']}")
                    else:
                        # Handle case where result is None, empty list, or not a list
                        result_type = type(result).__name__
                        message = f"No campaigns returned (result type: {result_type})"
                        if result is None:
                            message = "API returned None"
                        elif isinstance(result, list) and len(result) == 0:
                            message = "API returned empty list"
                        elif not isinstance(result, list):
                            message = f"API returned unexpected type: {result_type}"

                        source_results.append({
                            "source": source['campaign_type'],
                            "count": 0,
                            "status": "no_data",
                            "message": message
                        })
                        logger.warning(f"⚠️ No campaigns found for {source['campaign_type']}: {message}")

                except Exception as source_error:
                    source_results.append({
                        "source": source['campaign_type'],
                        "count": 0,
                        "status": "error",
                        "error": str(source_error)
                    })
                    logger.error(f"❌ Error fetching {source['campaign_type']} campaigns: {source_error}")
                    continue

            # Step 3: Save all campaigns to database
            logger.info(f"💾 Saving {total_fetched} campaigns to database...")

            if all_campaigns:
                # Pass "MIXED" as campaign_type since we have campaigns from multiple sources
                # The service will use individual campaign_type from each campaign's data
                save_result = self.campaign_service.save_campaigns_from_api(all_campaigns, campaign_type="MIXED")

                end_time = timezone.now()
                duration = end_time - start_time

                return self.success_response(
                    data={
                        "campaigns_deleted": deleted_count,
                        "campaigns_fetched": total_fetched,
                        "campaigns_saved": save_result.get('saved_count', 0),
                        "campaigns_updated": save_result.get('updated_count', 0),
                        "campaigns_skipped": save_result.get('skipped_count', 0),
                        "source_results": source_results,
                        "save_errors": save_result.get('errors', []),
                        "duration_seconds": duration.total_seconds(),
                        "completed_at": end_time.isoformat(),
                        "sequence_reset": sequence_reset_success,
                        "sequence_reset_requested": reset_sequence
                    },
                    message=f"Successfully synced {save_result.get('saved_count', 0)} campaigns from {len(source_results)} sources"
                )
            else:
                end_time = timezone.now()
                duration = end_time - start_time

                return self.success_response(
                    data={
                        "campaigns_deleted": deleted_count,
                        "campaigns_fetched": 0,
                        "campaigns_saved": 0,
                        "campaigns_updated": 0,
                        "campaigns_skipped": 0,
                        "source_results": source_results,
                        "save_errors": [],
                        "duration_seconds": duration.total_seconds(),
                        "completed_at": end_time.isoformat(),
                        "sequence_reset": sequence_reset_success,
                        "sequence_reset_requested": reset_sequence
                    },
                    message="No campaigns found from any source"
                )

        except Exception as e:
            logger.error(f"❌ Error in sync_all_campaigns: {str(e)}")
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

    def sync_exclusive_tiktok_shop_products(self, request):
        """
        Sync products for EXCLUSIVE_TIKTOK_SHOP campaigns only.

        Uses specific filtering rules:
        - campaign_type: EXCLUSIVE_TIKTOK_SHOP
        - query_type_filter: JOINED
        - status: UNSPECIFIED
        """
        try:
            from tiktok.services.campaign_products import CampaignProductService

            campaign_product_service = CampaignProductService()

            # Fetch and save products for EXCLUSIVE_TIKTOK_SHOP campaigns only
            result = campaign_product_service.fetch_and_save_campaign_products_by_type(
                campaign_type="EXCLUSIVE_TIKTOK_SHOP",
                query_type_filters=["JOINED"],  # Only JOINED, not AVAILABLE
                status_filters=["UNSPECIFIED"]
            )

            # Prepare response data
            response_data = {
                "campaigns_processed": result.get('total_campaigns', 0),
                "campaigns_successful": result.get('successful_campaigns', 0),
                "campaigns_failed": result.get('failed_campaigns', 0),
                "total_products_saved": result.get('total_products_saved', 0),
                "campaign_type": "EXCLUSIVE_TIKTOK_SHOP",
                "query_type_filter": "JOINED",  # Only JOINED
                "status_filter": "UNSPECIFIED",
                "success_rate": f"{(result.get('successful_campaigns', 0) / max(result.get('total_campaigns', 1), 1) * 100):.1f}%"
            }

            return self.success_response(
                data=response_data,
                message=f"Successfully synced products for {result.get('successful_campaigns', 0)} out of {result.get('total_campaigns', 0)} EXCLUSIVE_TIKTOK_SHOP campaigns"
            )

        except Exception as e:
            logger.error(f"❌ Error in sync_exclusive_tiktok_shop_products: {e}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def sync_seller_campaigns_products(self, request):
        """
        Sync products for SELLER_CAMPAIGNS only.

        Uses specific filtering rules:
        - campaign_type: SELLER_CAMPAIGNS
        - query_type_filter: JOINED
        - status: ONGOING
        """
        try:
            from tiktok.services.campaign_products import CampaignProductService

            campaign_product_service = CampaignProductService()

            # Fetch and save products for SELLER_CAMPAIGNS only
            result = campaign_product_service.fetch_and_save_campaign_products_by_type(
                campaign_type="SELLER_CAMPAIGNS",
                query_type_filters=["JOINED"],  # Only JOINED, not MARKETPLACE
                status_filters=["ONGOING"]  # Only ONGOING status
            )

            # Prepare response data
            response_data = {
                "campaigns_processed": result.get('total_campaigns', 0),
                "campaigns_successful": result.get('successful_campaigns', 0),
                "campaigns_failed": result.get('failed_campaigns', 0),
                "total_products_saved": result.get('total_products_saved', 0),
                "campaign_type": "SELLER_CAMPAIGNS",
                "query_type_filter": "JOINED",  # Only JOINED
                "status_filter": "ONGOING",  # Only ONGOING
                "success_rate": f"{(result.get('successful_campaigns', 0) / max(result.get('total_campaigns', 1), 1) * 100):.1f}%"
            }

            return self.success_response(
                data=response_data,
                message=f"Successfully synced products for {result.get('successful_campaigns', 0)} out of {result.get('total_campaigns', 0)} SELLER_CAMPAIGNS"
            )

        except Exception as e:
            logger.error(f"❌ Error in sync_seller_campaigns_products: {e}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def sync_gs_selling_campaigns_products(self, request):
        """
        Sync products for GS_SELLING_CAMPAIGNS only.

        Uses specific filtering rules:
        - campaign_type: GS_SELLING_CAMPAIGNS
        - query_type_filter: DEFAULT
        - status: ONGOING
        """
        try:
            from tiktok.services.campaign_products import CampaignProductService

            campaign_product_service = CampaignProductService()

            # Fetch and save products for GS_SELLING_CAMPAIGNS only
            result = campaign_product_service.fetch_and_save_campaign_products_by_type(
                campaign_type="GS_SELLING_CAMPAIGNS",
                query_type_filters=["DEFAULT"],
                status_filters=["ONGOING"]  # Only ONGOING status
            )

            # Prepare response data
            response_data = {
                "campaigns_processed": result.get('total_campaigns', 0),
                "campaigns_successful": result.get('successful_campaigns', 0),
                "campaigns_failed": result.get('failed_campaigns', 0),
                "total_products_saved": result.get('total_products_saved', 0),
                "campaign_type": "GS_SELLING_CAMPAIGNS",
                "query_type_filter": "DEFAULT",
                "status_filter": "ONGOING",  # Only ONGOING
                "success_rate": f"{(result.get('successful_campaigns', 0) / max(result.get('total_campaigns', 1), 1) * 100):.1f}%"
            }

            return self.success_response(
                data=response_data,
                message=f"Successfully synced products for {result.get('successful_campaigns', 0)} out of {result.get('total_campaigns', 0)} GS_SELLING_CAMPAIGNS"
            )

        except Exception as e:
            logger.error(f"❌ Error in sync_gs_selling_campaigns_products: {e}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def sync_other_campaign_types_products(self, request):
        """
        Sync products for MY_CAMPAIGNS campaign type.

        Uses specific filtering rules:
        - campaign_type: MY_CAMPAIGNS
        - query_type_filter: DEFAULT
        - status: ONGOING
        """
        try:
            from tiktok.services.campaign_products import CampaignProductService

            campaign_product_service = CampaignProductService()

            # Fetch and save products for MY_CAMPAIGNS only
            result = campaign_product_service.fetch_and_save_campaign_products_by_type(
                campaign_type="MY_CAMPAIGNS",  # Specifically MY_CAMPAIGNS
                query_type_filters=["DEFAULT"],
                status_filters=["ONGOING"]  # Only ONGOING status for MY_CAMPAIGNS
            )

            # Prepare response data
            response_data = {
                "campaigns_processed": result.get('total_campaigns', 0),
                "campaigns_successful": result.get('successful_campaigns', 0),
                "campaigns_failed": result.get('failed_campaigns', 0),
                "total_products_saved": result.get('total_products_saved', 0),
                "campaign_types_processed": result.get('campaign_types_processed', []),
                "query_type_filter": "DEFAULT",
                "status_filter": "ONGOING",  # Only ONGOING for MY_CAMPAIGNS
                "success_rate": f"{(result.get('successful_campaigns', 0) / max(result.get('total_campaigns', 1), 1) * 100):.1f}%"
            }

            return self.success_response(
                data=response_data,
                message=f"Successfully synced products for {result.get('successful_campaigns', 0)} out of {result.get('total_campaigns', 0)} MY_CAMPAIGNS"
            )

        except Exception as e:
            logger.error(f"❌ Error in sync_other_campaign_types_products: {e}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def match_sample_products(self, request):
        """
        Match new sample applications with campaign products.

        This method will:
        1. Get new sample applications from the database
        2. Search for matching products in campaign products using sample product IDs
        3. Create SampleProductMatch records for matches found
        """
        try:
            from tiktok.services.sample_product_matching import SampleProductMatchingService

            # Get optional limit parameter
            limit = request.GET.get('limit')
            if limit:
                try:
                    limit = int(limit)
                except ValueError:
                    return Response(
                        success=False,
                        status_code=status.HTTP_400_BAD_REQUEST,
                        errors={"limit": "Limit must be a valid integer"},
                    )

            matching_service = SampleProductMatchingService()

            # Perform the matching
            result = matching_service.match_new_sample_applications(limit=limit)

            # Prepare response data
            response_data = {
                "matching_result": result,
                "summary": {
                    "total_sample_applications_processed": result["total_sample_apps"],
                    "matches_found": result["matches_found"],
                    "new_matches_created": result["matches_created"],
                    "existing_matches_updated": result["matches_updated"],
                    "no_matches_found": result["no_matches"],
                    "errors_count": len(result["errors"]),
                    "success_rate": f"{((result['matches_found'] / result['total_sample_apps']) * 100):.1f}%" if result['total_sample_apps'] > 0 else "0%"
                }
            }

            # Add statistics
            stats = matching_service.get_matching_statistics()
            response_data["statistics"] = stats

            return self.success_response(
                data=response_data,
                message=f"Sample product matching completed. Processed {result['total_sample_apps']} sample applications, found {result['matches_found']} matches ({result['matches_created']} new, {result['matches_updated']} updated)."
            )

        except Exception as e:
            logger.error(f"❌ Unexpected error in match_sample_products handler: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def get_blacklisted_campaigns(self, request):
        """
        Get the list of blacklisted campaigns and their failure counts.

        This endpoint returns campaigns that have been blacklisted due to
        consistent first-page failures.
        """
        try:
            logger.info("📋 Retrieving blacklisted campaigns...")

            # Initialize the campaign product service to access blacklist
            campaign_service = CampaignProductService()

            # Get blacklist data
            blacklist = campaign_service.PROBLEMATIC_CAMPAIGNS

            # Prepare response data
            response_data = {
                "blacklisted_campaigns": dict(blacklist),
                "total_blacklisted": len(blacklist),
                "campaigns_to_skip": len([cid for cid, count in blacklist.items() if count >= 3])
            }

            logger.info(f"📋 Retrieved {len(blacklist)} blacklisted campaigns")

            return self.success_response(
                data=response_data,
                message=f"Retrieved {len(blacklist)} blacklisted campaigns ({response_data['campaigns_to_skip']} will be skipped)."
            )

        except Exception as e:
            logger.error(f"❌ Unexpected error in get_blacklisted_campaigns handler: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def clear_all_campaign_products(self, request):
        """
        Remove all campaign products from the campaign products table.

        This is a destructive operation that will delete ALL campaign products.
        Use with extreme caution - typically for data reset or cleanup purposes.

        Query Parameters:
        - reset_sequence (optional): If 'true', resets the auto-increment sequence to start from 1
        """
        try:
            from tiktok.models import CampaignProduct
            from django.db import transaction, connection

            # Check if sequence should be reset
            reset_sequence = request.GET.get('reset_sequence', 'false').lower() == 'true'

            # Get count before deletion for reporting
            total_products_before = CampaignProduct.objects.count()

            if total_products_before == 0:
                logger.info("📭 Campaign products table is already empty")
                return self.success_response(
                    data={
                        "products_deleted": 0,
                        "products_before": 0,
                        "products_after": 0,
                        "table_status": "already_empty",
                        "sequence_reset": False
                    },
                    message="Campaign products table was already empty. No action needed."
                )

            logger.warning(f"🗑️ DESTRUCTIVE OPERATION: About to delete {total_products_before} campaign products")
            if reset_sequence:
                logger.warning("🔄 SEQUENCE RESET: Will reset auto-increment sequence to start from 1")

            # Perform deletion in a transaction for safety
            with transaction.atomic():
                # Use raw SQL for efficient bulk deletion without loading records into memory
                with connection.cursor() as cursor:
                    table_name = CampaignProduct._meta.db_table

                    # Get exact count before deletion using raw SQL (more efficient)
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    actual_count_before = cursor.fetchone()[0]

                    logger.info(f"🗑️ Deleting {actual_count_before} campaign products using efficient bulk deletion...")

                    # Handle foreign key constraints by deleting referencing records first
                    logger.info("🔗 Checking for foreign key references...")

                    # Delete sample product matches that reference campaign products
                    try:
                        cursor.execute("DELETE FROM tiktok_sample_product_matches WHERE campaign_product_record_id IS NOT NULL")
                        sample_matches_deleted = cursor.rowcount
                        if sample_matches_deleted > 0:
                            logger.info(f"🗑️ Deleted {sample_matches_deleted} sample product matches to resolve foreign key constraints")
                    except Exception as fk_error:
                        logger.warning(f"⚠️ Could not delete sample product matches: {fk_error}")
                        # Continue anyway, the main deletion might still work

                    # Efficient bulk deletion using TRUNCATE (fastest) or DELETE (safer)
                    if reset_sequence:
                        # Use TRUNCATE for maximum efficiency when resetting sequence
                        # TRUNCATE is much faster than DELETE for large tables and handles CASCADE
                        cursor.execute(f"TRUNCATE TABLE {table_name} RESTART IDENTITY CASCADE")
                        deleted_count = actual_count_before
                        sequence_reset_success = True
                        logger.info(f"✅ Used TRUNCATE CASCADE for maximum efficiency - deleted {deleted_count} products and reset sequence")
                    else:
                        # Use DELETE without loading records into memory
                        cursor.execute(f"DELETE FROM {table_name}")
                        deleted_count = cursor.rowcount
                        sequence_reset_success = False
                        logger.info(f"✅ Used bulk DELETE - deleted {deleted_count} products")

                    # Verify deletion
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    actual_count_after = cursor.fetchone()[0]

                    if actual_count_after > 0:
                        raise Exception(f"Deletion failed: {actual_count_after} products still remain")

                # Reset auto-increment sequence if requested and not already done by TRUNCATE
                if reset_sequence and not sequence_reset_success:
                    try:
                        with connection.cursor() as cursor:
                            # Get the table name
                            table_name = CampaignProduct._meta.db_table

                            # Reset the auto-increment sequence (PostgreSQL syntax)
                            cursor.execute(f"ALTER SEQUENCE {table_name}_id_seq RESTART WITH 1;")
                            sequence_reset_success = True
                            logger.info("✅ Auto-increment sequence reset to start from 1")
                    except Exception as seq_error:
                        logger.error(f"⚠️ Failed to reset sequence: {seq_error}")
                        # Don't fail the entire operation if sequence reset fails
                        sequence_reset_success = False

                # Get count after deletion to verify
                total_products_after = CampaignProduct.objects.count()

            logger.info(f"✅ Successfully deleted {deleted_count} campaign products")
            logger.info(f"📊 Deletion method: {'TRUNCATE' if sequence_reset_success else 'DELETE'}")

            # Prepare response data
            response_data = {
                "products_deleted": deleted_count,
                "products_before": total_products_before,
                "products_after": total_products_after,
                "deletion_method": "TRUNCATE" if sequence_reset_success else "DELETE",
                "table_status": "cleared",
                "operation": "clear_all_campaign_products",
                "sequence_reset": sequence_reset_success if reset_sequence else False,
                "sequence_reset_requested": reset_sequence,
                "performance_optimized": True
            }

            return self.success_response(
                data=response_data,
                message=f"Successfully cleared all campaign products. Deleted {deleted_count} products from the database."
            )

        except Exception as e:
            logger.error(f"❌ Unexpected error in clear_all_campaign_products handler: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def sync_all_campaign_products_async(self, request):
        """
        Trigger asynchronous sync of all campaign products.

        This endpoint starts a background task and returns immediately with a task ID
        that can be used to check the status later.
        """
        try:
            logger.info("🚀 Starting asynchronous campaign products sync...")

            # Import the Celery task
            from tiktok.tasks import sync_campaign_products_async

            # Start the async task
            task = sync_campaign_products_async.delay()

            logger.info(f"✅ Async task started with ID: {task.id}")

            return self.success_response(
                data={
                    "task_id": task.id,
                    "status": "started",
                    "message": "Campaign products sync started in background"
                },
                message=f"Async sync task started with ID: {task.id}. Use this ID to check status."
            )

        except Exception as e:
            logger.error(f"❌ Unexpected error starting async sync: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def get_async_task_status(self, request):
        """
        Get the status of an asynchronous task.

        This endpoint allows checking the status and result of a background task.
        """
        try:
            task_id = request.GET.get('task_id')

            if not task_id:
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors={"task_id": "Task ID is required"},
                )

            logger.info(f"📋 Checking status for task: {task_id}")

            # Import Celery app to check task status
            from config.celery import app as celery_app

            # Get task result
            task_result = celery_app.AsyncResult(task_id)

            response_data = {
                "task_id": task_id,
                "status": task_result.status,
                "ready": task_result.ready(),
                "successful": task_result.successful() if task_result.ready() else None,
                "result": task_result.result if task_result.ready() else None,
                "traceback": task_result.traceback if task_result.failed() else None
            }

            logger.info(f"📊 Task {task_id} status: {task_result.status}")

            return self.success_response(
                data=response_data,
                message=f"Task {task_id} status: {task_result.status}"
            )

        except Exception as e:
            logger.error(f"❌ Unexpected error checking task status: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def cleanup_duplicate_campaign_products(self, request):
        """
        Clean up duplicate campaign products in the database.

        Args:
            request: HTTP request with optional query parameters

        Returns:
            Response with cleanup results
        """
        logger.info("🧹 Starting campaign products cleanup")

        try:
            # Parse query parameters
            dry_run = request.GET.get('dry_run', 'false').lower() == 'true'
            limit = request.GET.get('limit')
            if limit:
                limit = int(limit)

            logger.info(f"🔧 Cleanup parameters: dry_run={dry_run}, limit={limit}")

            # Use the campaign product service for cleanup
            campaign_service = CampaignProductService()
            result = campaign_service.cleanup_duplicate_products(
                dry_run=dry_run,
                limit=limit
            )

            logger.info(f"✅ Cleanup completed: {result['records_deleted']} deleted, {result['records_kept']} kept")

            return Response(
                success=True,
                status_code=status.HTTP_200_OK,
                data=result,
                message="Campaign products cleanup completed successfully"
            )

        except ValueError as e:
            logger.error(f"❌ Invalid parameter: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"parameter_error": str(e)},
                message="Invalid request parameters"
            )

        except Exception as e:
            logger.error(f"❌ Cleanup failed: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="Cleanup operation failed"
            )

    def cleanup_closed_campaign_products(self, request):
        """
        Clean up campaign products from CLOSED campaigns.

        CLOSED campaigns are no longer active, so their products should be removed
        to keep the database clean and avoid processing ended campaigns.

        Query Parameters:
        - dry_run (bool): If true, only show what would be deleted (default: true)

        Returns:
            Response with cleanup results
        """
        logger.info("🧹 Starting CLOSED campaign products cleanup")

        try:
            # Parse query parameters
            dry_run = request.GET.get('dry_run', 'true').lower() == 'true'

            logger.info(f"🔧 Cleanup parameters: dry_run={dry_run}")

            # Use the campaign product service for cleanup
            campaign_service = CampaignProductService()
            result = campaign_service.cleanup_closed_campaign_products(dry_run=dry_run)

            logger.info(f"✅ CLOSED campaign cleanup completed: {result['products_deleted']} products processed")

            return Response(
                success=True,
                status_code=status.HTTP_200_OK,
                data=result,
                message="CLOSED campaign products cleanup completed successfully"
            )

        except Exception as e:
            logger.error(f"❌ CLOSED campaign cleanup failed: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="CLOSED campaign products cleanup failed"
            )

    def cleanup_closed_campaigns(self, request):
        """
        Clean up CLOSED campaigns from the campaigns table.

        CLOSED campaigns are no longer active, so they can be removed
        to keep the database clean and reduce storage overhead.

        Query Parameters:
        - dry_run (bool): If true, only show what would be deleted (default: true)

        Returns:
            Response with cleanup results
        """
        logger.info("🧹 Starting CLOSED campaigns cleanup")

        try:
            # Parse query parameters
            dry_run = request.GET.get('dry_run', 'true').lower() == 'true'

            logger.info(f"🔧 Cleanup parameters: dry_run={dry_run}")

            # Use the campaign product service for cleanup
            campaign_service = CampaignProductService()
            result = campaign_service.cleanup_closed_campaigns(dry_run=dry_run)

            logger.info(f"✅ CLOSED campaigns cleanup completed: {result['campaigns_deleted']} campaigns processed")

            return Response(
                success=True,
                status_code=status.HTTP_200_OK,
                data=result,
                message="CLOSED campaigns cleanup completed successfully"
            )

        except Exception as e:
            logger.error(f"❌ CLOSED campaigns cleanup failed: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="CLOSED campaigns cleanup failed"
            )

    def cleanup_all_closed_data(self, request):
        """
        Comprehensive cleanup of all CLOSED campaign data.

        This endpoint performs both:
        1. CLOSED campaign products cleanup
        2. CLOSED campaigns cleanup

        Query Parameters:
        - dry_run (bool): If true, only show what would be deleted (default: true)

        Returns:
            Response with comprehensive cleanup results
        """
        logger.info("🧹 Starting comprehensive CLOSED campaign data cleanup")

        try:
            # Parse query parameters
            dry_run = request.GET.get('dry_run', 'true').lower() == 'true'

            logger.info(f"🔧 Cleanup parameters: dry_run={dry_run}")

            # Use the campaign product service for cleanup
            campaign_service = CampaignProductService()

            # Step 1: Clean up products from CLOSED campaigns
            logger.info("🔄 Step 1: Cleaning up products from CLOSED campaigns...")
            products_result = campaign_service.cleanup_closed_campaign_products(dry_run=dry_run)

            # Step 2: Clean up CLOSED campaigns themselves
            logger.info("🔄 Step 2: Cleaning up CLOSED campaigns...")
            campaigns_result = campaign_service.cleanup_closed_campaigns(dry_run=dry_run)

            # Combine results
            total_processing_time = float(products_result['processing_time'].replace('s', '')) + float(campaigns_result['processing_time'].replace('s', ''))

            combined_result = {
                "products_cleanup": products_result,
                "campaigns_cleanup": campaigns_result,
                "summary": {
                    "total_products_deleted": products_result['products_deleted'],
                    "total_campaigns_deleted": campaigns_result['campaigns_deleted'],
                    "dry_run": dry_run,
                    "total_processing_time": f"{total_processing_time:.2f}s"
                }
            }

            logger.info(f"✅ Comprehensive CLOSED cleanup completed: "
                       f"{products_result['products_deleted']} products + "
                       f"{campaigns_result['campaigns_deleted']} campaigns processed")

            return Response(
                success=True,
                status_code=status.HTTP_200_OK,
                data=combined_result,
                message="Comprehensive CLOSED campaign data cleanup completed successfully"
            )

        except Exception as e:
            logger.error(f"❌ Comprehensive CLOSED cleanup failed: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="Comprehensive CLOSED campaign data cleanup failed"
            )

    def sync_single_campaign_products(self, request):
        """
        Fetch and save products for a single campaign with detailed debugging information.

        This method will:
        1. Validate the campaign_id parameter
        2. Check if campaign exists in database
        3. Call TikTok API to get ALL pages of products for that campaign
        4. Save all products to the database
        5. Return detailed statistics and product information
        """
        try:
            # Get and validate campaign_id parameter
            campaign_id = request.GET.get('campaign_id')
            if not campaign_id:
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors={"campaign_id": "Campaign ID is required"},
                    message="Please provide a campaign_id parameter"
                )

            # Get optional parameters
            include_products = request.GET.get('include_products', 'true').lower() == 'true'

            logger.info(f"🚀 Starting single campaign products sync for campaign: {campaign_id}")
            logger.info(f"📋 Parameters: include_products={include_products}")

            # Check if campaign exists in database
            from tiktok.models import Campaign
            try:
                campaign = Campaign.objects.get(campaign_id=campaign_id)
                logger.info(f"✅ Campaign found in database: {campaign.name}")
            except Campaign.DoesNotExist:
                logger.warning(f"⚠️ Campaign {campaign_id} not found in database - will sync anyway")
                campaign = None

            # Import the service
            from tiktok.services.campaign_products import CampaignProductService
            campaign_product_service = CampaignProductService()

            # Fetch products for the single campaign
            import time
            start_time = time.time()

            try:
                # Initialize variables
                is_partial_result = False
                timeout_reason = None

                # Check if this campaign is in the problematic campaigns list
                if campaign_id in campaign_product_service.PROBLEMATIC_CAMPAIGNS:
                    failure_count = campaign_product_service.PROBLEMATIC_CAMPAIGNS[campaign_id]
                    logger.info(f"🔄 Campaign {campaign_id} is in problematic list (failures: {failure_count}) - using small page strategy")
                    products_data = campaign_product_service._get_campaign_products_with_small_pages(campaign_id, initial_page_size=50)
                    # For small page strategy, we don't have request_id tracking yet
                    api_request_id = "N/A (small page strategy)"
                    total_pages = "N/A"
                else:
                    # Use the new method that returns request_id
                    result = campaign_product_service.partner_api.get_campaign_products_with_request_id(
                        campaign_id=campaign_id
                    )
                    products_data = result["products"]
                    api_request_id = result["request_id"]
                    total_pages = result["total_pages"]
                    is_partial_result = result.get("partial_result", False)
                    timeout_reason = result.get("timeout_reason", None)

                processing_time = time.time() - start_time

                if products_data:
                    # Save products to database
                    save_result = campaign_product_service.save_products_from_api(campaign_id, products_data)

                    # Prepare detailed response
                    response_data = {
                        "campaign_id": campaign_id,
                        "campaign_info": {
                            "name": campaign.name if campaign else "Unknown",
                            "exists_in_db": campaign is not None
                        },
                        "sync_result": {
                            "total_products_found": len(products_data),
                            "products_saved": save_result['saved_count'],
                            "products_updated": save_result['updated_count'],
                            "products_skipped": save_result.get('skipped_count', 0),
                            "processing_time_seconds": round(processing_time, 2),
                            "total_pages_processed": total_pages,
                            "errors": save_result.get('errors', [])
                        },
                        "tiktok_api_info": {
                            "request_id": api_request_id,
                            "total_pages": total_pages,
                            "partial_result": is_partial_result,
                            "timeout_reason": timeout_reason
                        }
                    }

                    # Add product sample if requested
                    if include_products and products_data:
                        # Show first 10 products with key details
                        products_sample = []
                        for product in products_data[:10]:
                            # Extract pricing information
                            lowest_price = product.get('lowest_price', {})
                            price_display = f"{lowest_price.get('amount', 'N/A')} {lowest_price.get('currency', '')}" if lowest_price else 'N/A'

                            # Extract commission rate (convert from integer to percentage)
                            total_commission = product.get('total_commission_rate', 0)
                            commission_display = f"{total_commission / 100:.2f}%" if total_commission else "0%"

                            # Extract product name and truncate if needed
                            product_name = product.get('name', 'N/A')
                            title_display = product_name[:50] + ('...' if len(product_name) > 50 else '') if product_name != 'N/A' else 'N/A'

                            product_sample = {
                                "product_id": product.get('id'),
                                "title": title_display,
                                "shop_name": product.get('shop_name', 'N/A'),
                                "price": price_display.strip(),
                                "commission_rate": commission_display,
                                "review_status": product.get('review_status', 'N/A'),
                                "status": "saved" if product.get('id') in [p.get('id') for p in products_data[:save_result['saved_count']]] else "updated"
                            }
                            products_sample.append(product_sample)

                        response_data["products_sample"] = products_sample
                        response_data["products_sample_note"] = f"Showing first {len(products_sample)} of {len(products_data)} products"

                    success_message = f"Campaign {campaign_id} products sync completed. Found {len(products_data)} products, saved {save_result['saved_count']} new, updated {save_result['updated_count']} existing."

                    if save_result.get('errors'):
                        success_message += f" {len(save_result['errors'])} errors occurred during saving."

                    return self.success_response(
                        data=response_data,
                        message=success_message
                    )
                else:
                    # No products found
                    response_data = {
                        "campaign_id": campaign_id,
                        "campaign_info": {
                            "name": campaign.name if campaign else "Unknown",
                            "exists_in_db": campaign is not None
                        },
                        "sync_result": {
                            "total_products_found": 0,
                            "products_saved": 0,
                            "products_updated": 0,
                            "products_skipped": 0,
                            "processing_time_seconds": round(processing_time, 2),
                            "total_pages_processed": total_pages,
                            "errors": []
                        },
                        "tiktok_api_info": {
                            "request_id": api_request_id,
                            "total_pages": total_pages
                        }
                    }

                    return self.success_response(
                        data=response_data,
                        message=f"Campaign {campaign_id} has no products or all pages were empty."
                    )

            except Exception as api_error:
                processing_time = time.time() - start_time
                error_message = str(api_error)

                # Provide specific error information
                if "404" in error_message:
                    return Response(
                        success=False,
                        status_code=status.HTTP_404_NOT_FOUND,
                        errors={"campaign_id": f"Campaign {campaign_id} not found in TikTok API"},
                        message=f"Campaign {campaign_id} does not exist or is not accessible"
                    )
                elif "504" in error_message or "timeout" in error_message.lower():
                    # Try to extract any partial results from the error
                    partial_data = {}
                    if hasattr(api_error, 'args') and len(api_error.args) > 0:
                        # Check if this is a partial result from our enhanced timeout handling
                        if isinstance(api_error.args[0], dict) and "partial_result" in str(api_error.args[0]):
                            try:
                                # This would be if we passed partial results through the exception
                                partial_data = api_error.args[0]
                            except:
                                pass

                    response_data = {
                        "campaign_id": campaign_id,
                        "campaign_info": {
                            "name": campaign.name if campaign else "Unknown",
                            "exists_in_db": campaign is not None
                        },
                        "sync_result": {
                            "total_products_found": 0,
                            "products_saved": 0,
                            "products_updated": 0,
                            "products_skipped": 0,
                            "processing_time_seconds": round(processing_time, 2),
                            "total_pages_processed": 0,
                            "errors": ["Timeout occurred during sync"]
                        },
                        "tiktok_api_info": {
                            "request_id": partial_data.get("request_id", ""),
                            "total_pages": partial_data.get("total_pages", 0),
                            "partial_result": True,
                            "timeout_reason": partial_data.get("timeout_reason", "API Timeout")
                        }
                    }

                    return Response(
                        success=False,
                        status_code=status.HTTP_408_REQUEST_TIMEOUT,
                        data=response_data,
                        errors={"timeout": f"TikTok API timeout after {processing_time:.1f} seconds"},
                        message=f"Campaign {campaign_id} sync timed out - campaign may be too large"
                    )
                else:
                    raise api_error  # Re-raise for general error handling

        except Exception as e:
            logger.error(f"❌ Unexpected error in sync_single_campaign_products handler: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="Single campaign products sync failed"
            )

    def update_campaign_product_counts(self, request):
        """
        Update product counts for campaigns.

        Args:
            request: HTTP request with optional campaign_ids parameter

        Returns:
            Response with update results
        """
        logger.info("🔢 Starting campaign product counts update")

        try:
            # Get campaign IDs from query parameters
            campaign_ids_param = request.GET.get('campaign_ids')
            campaign_ids = None

            if campaign_ids_param:
                campaign_ids = [cid.strip() for cid in campaign_ids_param.split(',') if cid.strip()]
                logger.info(f"📋 Updating product counts for specific campaigns: {campaign_ids}")
            else:
                logger.info("📋 Updating product counts for all campaigns")

            # Update product counts using the campaign service
            result = self.campaign_service.update_product_counts(campaign_ids)

            # Prepare success message
            if result["campaigns_updated"] > 0:
                message = f"Successfully updated product counts for {result['campaigns_updated']} out of {result['campaigns_processed']} campaigns"
            else:
                message = f"All {result['campaigns_processed']} campaigns already have correct product counts"

            logger.info(f"✅ {message}")

            return Response(
                success=True,
                data=result,
                message=message,
                status_code=status.HTTP_200_OK
            )

        except Exception as e:
            logger.error(f"❌ Error updating campaign product counts: {e}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            return Response(
                success=False,
                errors={"error": str(e)},
                message="Failed to update campaign product counts",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def reset_circuit_breaker(self, request):
        """
        Manually reset the circuit breaker to CLOSED state.

        This can be used when the circuit breaker is OPEN due to previous failures
        and you want to immediately retry API calls without waiting for the timeout.
        """
        try:
            from utils.api_retry import reset_circuit_breaker, get_circuit_breaker_status

            # Get status before reset
            status_before = get_circuit_breaker_status()
            logger.info(f"🔍 Circuit breaker status before reset: {status_before}")

            # Reset the circuit breaker
            reset_circuit_breaker()

            # Get status after reset
            status_after = get_circuit_breaker_status()
            logger.info(f"✅ Circuit breaker status after reset: {status_after}")

            return self.success_response(
                data={
                    "status_before": status_before,
                    "status_after": status_after,
                    "reset_successful": True,
                    "message": "Circuit breaker has been manually reset to CLOSED state"
                },
                message="Circuit breaker successfully reset. You can now retry API calls."
            )

        except Exception as e:
            logger.error(f"❌ Error resetting circuit breaker: {e}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="Failed to reset circuit breaker"
            )

    def get_circuit_breaker_status(self, request):
        """
        Get the current circuit breaker status for monitoring.

        Returns information about the circuit breaker state, failure count,
        and when it will automatically reset.
        """
        try:
            from utils.api_retry import get_circuit_breaker_status

            status_info = get_circuit_breaker_status()

            # Calculate time remaining if circuit breaker is OPEN
            time_remaining = None
            if status_info['state'] == 'OPEN' and status_info.get('last_failure_time'):
                from datetime import datetime
                try:
                    last_failure = datetime.fromisoformat(status_info['last_failure_time'])
                    timeout_seconds = status_info.get('timeout', 600)
                    elapsed = (datetime.now() - last_failure).total_seconds()
                    time_remaining = max(0, timeout_seconds - elapsed)
                except:
                    time_remaining = None

            response_data = {
                **status_info,
                "time_remaining_seconds": time_remaining,
                "time_remaining_minutes": time_remaining / 60 if time_remaining else None,
                "can_reset_now": time_remaining is None or time_remaining <= 0
            }

            logger.info(f"📊 Circuit breaker status requested: {response_data}")

            return self.success_response(
                data=response_data,
                message=f"Circuit breaker is currently {status_info['state']}"
            )

        except Exception as e:
            logger.error(f"❌ Error getting circuit breaker status: {e}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="Failed to get circuit breaker status"
            )

    def cleanup_non_approved_products(self, request):
        """
        Clean up campaign products that are not APPROVED.

        This removes products with review_status: PENDING, REJECTED, PENDING_CLOSED, CLOSED, etc.
        Only keeps products with review_status: APPROVED.

        Query Parameters:
        - dry_run (optional): If 'true', shows what would be deleted without deleting (default: true)
        """
        try:
            # Parse query parameters
            dry_run = request.GET.get('dry_run', 'true').lower() == 'true'

            logger.info(f"🧹 Starting non-APPROVED products cleanup (dry_run={dry_run})")

            # Use the campaign product service for cleanup
            campaign_service = CampaignProductService()
            result = campaign_service.cleanup_non_approved_products(dry_run=dry_run)

            logger.info(f"✅ Non-APPROVED products cleanup completed: {result['products_deleted']} products processed")

            return Response(
                success=True,
                status_code=status.HTTP_200_OK,
                data=result,
                message=result['message']
            )

        except Exception as e:
            logger.error(f"❌ Error during non-APPROVED products cleanup: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=f"Failed to cleanup non-APPROVED products: {str(e)}"
            )

    def delete_campaign_products(self, request):
        """
        Delete all products for a specific campaign from the campaign products table.

        This method will:
        1. Validate the campaign_id parameter
        2. Check if campaign products exist for the given campaign
        3. Delete all related records (affiliate links, sample product matches) first
        4. Delete all campaign products for the campaign
        5. Update the campaign's product count to 0
        6. Return deletion statistics

        Args:
            request: HTTP request with campaign_id parameter

        Returns:
            Response with deletion results and statistics
        """
        try:
            # Get and validate campaign_id parameter
            campaign_id = request.GET.get('campaign_id')
            if not campaign_id:
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors={"campaign_id": "Campaign ID is required"},
                    message="Please provide a campaign_id parameter"
                )

            logger.info(f"🗑️ Starting deletion of campaign products for campaign {campaign_id}")

            from tiktok.tables.campaign_products import CampaignProduct
            from tiktok.tables.affiliate_links import AffiliateLink
            from tiktok.tables.sample_product_matches import SampleProductMatch
            from tiktok.tables.campaigns import Campaign
            from django.db import transaction
            import time

            start_time = time.time()

            # Check if campaign products exist
            campaign_products = CampaignProduct.objects.filter(campaign_id=campaign_id)
            products_count = campaign_products.count()

            if products_count == 0:
                return Response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    data={
                        "campaign_id": campaign_id,
                        "products_deleted": 0,
                        "affiliate_links_deleted": 0,
                        "sample_matches_deleted": 0,
                        "processing_time_seconds": round(time.time() - start_time, 3),
                        "message": "No products found for this campaign"
                    },
                    message=f"Campaign {campaign_id} has no products to delete"
                )

            logger.info(f"📊 Found {products_count} products to delete for campaign {campaign_id}")

            # Get product IDs for related record cleanup
            product_ids = list(campaign_products.values_list('product_id', flat=True))

            # Use transaction for data consistency
            with transaction.atomic():
                # Delete related records first to avoid foreign key constraints

                # 1. Delete affiliate links for these products
                affiliate_links_deleted = AffiliateLink.objects.filter(
                    product_id__in=product_ids,
                    campaign_id=campaign_id
                ).delete()[0]

                # 2. Delete sample product matches for these products
                sample_matches_deleted = SampleProductMatch.objects.filter(
                    sample_product_id__in=product_ids
                ).delete()[0]

                # 3. Delete campaign products
                products_deleted = campaign_products.delete()[0]

                # 4. Update campaign product count to 0
                campaign_updated = False
                try:
                    campaign = Campaign.objects.get(campaign_id=campaign_id)
                    campaign.product_count = 0
                    campaign.save(update_fields=['product_count'])
                    campaign_updated = True
                    logger.info(f"✅ Updated campaign {campaign_id} product count to 0")
                except Campaign.DoesNotExist:
                    logger.warning(f"⚠️ Campaign {campaign_id} not found in campaigns table")
                except Exception as e:
                    logger.warning(f"⚠️ Failed to update campaign product count: {str(e)}")

            processing_time = time.time() - start_time

            logger.info(f"✅ Successfully deleted {products_deleted} products for campaign {campaign_id}")
            logger.info(f"🔗 Deleted {affiliate_links_deleted} affiliate links")
            logger.info(f"🎯 Deleted {sample_matches_deleted} sample product matches")
            logger.info(f"⏱️ Processing time: {processing_time:.3f} seconds")

            response_data = {
                "campaign_id": campaign_id,
                "products_deleted": products_deleted,
                "affiliate_links_deleted": affiliate_links_deleted,
                "sample_matches_deleted": sample_matches_deleted,
                "campaign_updated": campaign_updated,
                "processing_time_seconds": round(processing_time, 3),
                "deletion_summary": {
                    "total_records_deleted": products_deleted + affiliate_links_deleted + sample_matches_deleted,
                    "tables_affected": [
                        "tiktok_campaign_products",
                        "tiktok_affiliate_links",
                        "tiktok_sample_product_matches",
                        "tiktok_campaigns (product_count updated)"
                    ]
                }
            }

            return Response(
                success=True,
                status_code=status.HTTP_200_OK,
                data=response_data,
                message=f"Successfully deleted {products_deleted} products and related records for campaign {campaign_id}"
            )

        except Exception as e:
            logger.error(f"❌ Error deleting campaign products for campaign {campaign_id}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message=f"Failed to delete campaign products for campaign {campaign_id}"
            )

    def sync_campaigns_daily(self, request):
        """
        Trigger daily incremental campaign sync.

        This method compares today's campaigns from TikTok API with existing campaigns:
        - Deletes campaigns that are no longer available (and their products)
        - Adds new campaigns and fetches their products
        - Updates existing campaigns with fresh data
        """
        logger.info("🚀 Starting daily incremental campaign sync via API")

        try:
            from tiktok.tasks import sync_campaigns_daily as sync_campaigns_daily_task

            # Execute the task synchronously for API call
            result = sync_campaigns_daily_task()

            if result.get('status') == 'completed':
                return Response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    data=result,
                    message="Daily incremental campaign sync completed successfully"
                )
            elif result.get('status') == 'error':
                return Response(
                    success=False,
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    errors={"error": result.get('error', 'Unknown error')},
                    message="Daily campaign sync failed"
                )
            else:
                return Response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    data=result,
                    message="Daily campaign sync completed with warnings"
                )

        except Exception as e:
            logger.error(f"❌ Error during daily campaign sync: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
                message="Failed to execute daily campaign sync"
            )
