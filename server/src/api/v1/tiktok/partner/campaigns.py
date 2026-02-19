from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import JSONParser, FormParser, MultiPartParser
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiExample, extend_schema
from drf_spectacular.openapi import AutoSchema
from core.logger import logger
from tiktok.handlers.campaigns import CampaignHandler
from tiktok.services.affiliate_links import AffiliateLinkService
from tiktok.models import TimeoutCampaign
from core.constants import TIKTOK_CAMPAIGNS
from tiktok.serializers.campaigns import (
    CampaignSearchSerializer,
    CampaignResponseSerializer
)
from rest_framework import serializers


class CampaignProductSerializer(serializers.Serializer):
    """Serializer for campaign product data"""

    id = serializers.IntegerField(help_text="Database ID")
    product_id = serializers.CharField(help_text="TikTok product ID")
    campaign_id = serializers.CharField(help_text="TikTok campaign ID")
    name = serializers.CharField(help_text="Product name")
    shop_name = serializers.CharField(help_text="Shop name")
    main_image_url = serializers.URLField(required=False, help_text="Main product image URL")
    product_description = serializers.CharField(required=False, help_text="Product description")

    # Category information
    category_id = serializers.CharField(required=False, help_text="Category ID")
    category_name = serializers.CharField(required=False, help_text="Category name")

    # Status and availability
    review_status = serializers.CharField(help_text="Review status (Always APPROVED - only approved products are stored)")
    is_available = serializers.BooleanField(help_text="Product availability")

    # Pricing information
    lowest_price_amount = serializers.CharField(required=False, help_text="Lowest price amount")
    lowest_price_currency = serializers.CharField(required=False, help_text="Lowest price currency")
    highest_price_amount = serializers.CharField(required=False, help_text="Highest price amount")
    highest_price_currency = serializers.CharField(required=False, help_text="Highest price currency")
    lowest_price_formatted = serializers.CharField(required=False, help_text="Formatted lowest price (e.g., 'USD 25.99')")

    # Inventory and sales
    inventory = serializers.IntegerField(required=False, help_text="Available inventory")
    product_sales = serializers.IntegerField(required=False, help_text="Total product sales")
    sample_quota = serializers.IntegerField(required=False, help_text="Sample quota")

    # Commission rates (as percentages for display)
    total_commission_rate = serializers.FloatField(required=False, help_text="Total commission rate (%)")
    creator_commission_rate = serializers.FloatField(required=False, help_text="Creator commission rate (%)")
    partner_commission_rate = serializers.FloatField(required=False, help_text="Partner commission rate (%)")
    open_collaboration_commission_rate = serializers.FloatField(required=False, help_text="Open collaboration commission rate (%)")
    calculated_commission_rate = serializers.FloatField(required=False, help_text="Calculated commission rate with 0.50 multiplier (50% split to creator, floor rounding) (%)")

    # Timestamps
    created_at = serializers.DateTimeField(help_text="Record creation timestamp")
    updated_at = serializers.DateTimeField(help_text="Record last update timestamp")
    last_synced_at = serializers.DateTimeField(help_text="Last sync timestamp")


class GenerateAffiliateLinkSerializer(serializers.Serializer):
    """Serializer for generating affiliate links"""

    campaign_id = serializers.CharField(
        max_length=100,
        help_text='TikTok campaign ID (e.g., "7373988288167036678")'
    )

    product_id = serializers.CharField(
        max_length=100,
        help_text='TikTok product ID (e.g., "1730064726487763199")'
    )

    creator_commission_rate = serializers.IntegerField(
        min_value=100,
        max_value=5000,
        help_text='Commission rate as integer (1000 = 10.00%, 2200 = 22.00%)'
    )


class GetCampaignsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_get_campaigns",
        summary="Get Campaigns",
        request=CampaignSearchSerializer,
        responses={
            200: OpenApiResponse(
                description="Campaigns retrieved successfully",
                response=CampaignResponseSerializer
            ),
            400: OpenApiResponse(description="Invalid data"),
            500: OpenApiResponse(
                description="Internal server error",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {
                            "error": "TikTok API server error after 5 attempts: 504 Server Error: Gateway Time-out"
                        },
                        "message": "Enhanced retry mechanism automatically retried 504/502/503 errors with exponential backoff"
                    }
                }
            ),
            503: OpenApiResponse(
                description="Circuit breaker protection active - TikTok API temporarily unavailable",
                examples={
                    "application/json": {
                        "success": False,
                        "circuit_breaker_open": True,
                        "errors": ["Circuit breaker is OPEN. Try again in 300 seconds"],
                        "message": "API protection activated due to repeated failures. Existing data preserved."
                    }
                }
            ),
        },
    )
    def post(self, request):
        return CampaignHandler().get_campaigns(request)


class GetCampaignProductsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_get_campaign_products",
        summary="Get Campaign Products",
        parameters=[
            OpenApiParameter(
                name="campaign_id",
                description="Campaign ID to get products for",
                required=True,
                type=str,
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name="product_name",
                description="Filter by product name",
                required=False,
                type=str,
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name="product_id",
                description="Filter by product ID",
                required=False,
                type=str,
                location=OpenApiParameter.QUERY
            ),
            OpenApiParameter(
                name="shop_name",
                description="Filter by shop name",
                required=False,
                type=str,
                location=OpenApiParameter.QUERY
            ),

            OpenApiParameter(
                name="category_id",
                description="Filter by category ID",
                required=False,
                type=str,
                location=OpenApiParameter.QUERY
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="Campaign products retrieved successfully"
            ),
            400: OpenApiResponse(description="Invalid data"),
            500: OpenApiResponse(
                description="Internal server error with enhanced retry mechanism",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {
                            "error": "TikTok API server error after 5 attempts: 504 Server Error: Gateway Time-out"
                        },
                        "message": "504/502/503 errors are automatically retried with exponential backoff (2s→4s→8s→16s)"
                    }
                }
            ),
            503: OpenApiResponse(
                description="Circuit breaker protection - API temporarily unavailable",
                examples={
                    "application/json": {
                        "success": False,
                        "circuit_breaker_open": True,
                        "errors": ["Circuit breaker is OPEN. API protection active."],
                        "message": "TikTok API is experiencing issues. Circuit breaker activated to prevent cascading failures."
                    }
                }
            ),
        },
    )
    def get(self, request):
        return CampaignHandler().get_campaign_products(request)


class SyncAllCampaignsView(APIView):
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_sync_all_campaigns",
        summary="🔄 Sync All Campaigns",

        request=EmptySerializer,
        responses={
            200: OpenApiResponse(
                description="✅ Campaigns synced successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "campaigns_deleted": 45,
                            "campaigns_fetched": 52,
                            "campaigns_saved": 50,
                            "campaigns_updated": 0,
                            "campaigns_skipped": 2,
                            "source_results": [
                                {
                                    "source": "EXCLUSIVE_TIKTOK_SHOP",
                                    "count": 15,
                                    "status": "success"
                                },
                                {
                                    "source": "MY_CAMPAIGNS",
                                    "count": 20,
                                    "status": "success"
                                },
                                {
                                    "source": "SELLER_CAMPAIGNS",
                                    "count": 12,
                                    "status": "success"
                                },
                                {
                                    "source": "GS_SELLING_CAMPAIGNS",
                                    "count": 5,
                                    "status": "success"
                                }
                            ],
                            "save_errors": [],
                            "duration_seconds": 12.5,
                            "completed_at": "2025-11-09T10:15:30.123456Z",
                            "sequence_reset": True,
                            "sequence_reset_requested": True
                        },
                        "message": "Successfully synced 50 campaigns from 4 sources"
                    }
                }
            ),
            500: OpenApiResponse(
                description="❌ Internal server error during sync",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {"error": "TikTok API connection failed"},
                        "message": "Campaign sync failed"
                    }
                }
            ),
        },
    )
    def post(self, request):
        """
        🔄 Sync All Campaigns

        Clears existing campaigns and fetches fresh data from all TikTok campaign sources.
        """
        return CampaignHandler().sync_all_campaigns(request)


class SyncAllCampaignProductsView(APIView):
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_sync_all_campaign_products",
        summary="🔄 Sync All Campaign Products",

        responses={
            200: OpenApiResponse(
                description="✅ Campaign products sync completed successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "sync_result": {
                                "total_campaigns": 53,
                                "successful_campaigns": 52,
                                "failed_campaigns": 1,
                                "total_products_saved": 245,
                                "total_products_updated": 89,
                                "errors": ["Failed to process campaign 123: API timeout"]
                            },
                            "summary": {
                                "total_campaigns_processed": 53,
                                "successful_campaigns": 52,
                                "failed_campaigns": 1,
                                "total_products_saved": 245,
                                "total_products_updated": 89,
                                "success_rate": "98.1%"
                            }
                        },
                        "message": "Campaign products sync completed. Processed 53 campaigns, saved 245 new products, updated 89 existing products."
                    }
                }
            ),
            500: OpenApiResponse(
                description="❌ Internal server error with enhanced retry and data protection",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {
                            "error": "TikTok API server error after 5 attempts: 504 Server Error: Gateway Time-out"
                        },
                        "message": "Enhanced retry mechanism: 504/502/503 errors automatically retried with exponential backoff. Data preserved during failures.",
                        "backup_used": True,
                        "campaigns_restored": 25,
                        "products_restored": 1250
                    }
                }
            ),
            503: OpenApiResponse(
                description="🚨 Circuit breaker protection active - TikTok API temporarily unavailable",
                examples={
                    "application/json": {
                        "success": False,
                        "status": "error",
                        "circuit_breaker_open": True,
                        "errors": ["Circuit breaker is OPEN. Try again in 600 seconds"],
                        "message": "TikTok API protection activated. Existing campaign and product data preserved to prevent data loss.",
                        "campaigns_deleted": 0,
                        "campaign_products_deleted": 0,
                        "backup_used": False
                    }
                }
            ),
        },
    )
    def post(self, request):
        """
        🔄 Sync All Campaign Products

        Fetches and stores products for all campaigns in the database.
        This is the main API to keep your product catalog up-to-date.
        """
        return CampaignHandler().sync_all_campaign_products(request)


class SyncExclusiveTikTokShopProductsView(APIView):
    """
    Sync products for EXCLUSIVE_TIKTOK_SHOP campaigns only.

    Uses specific rules: query_type_filter="JOINED", status="UNSPECIFIED"
    """
    permission_classes = [AllowAny]

    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_sync_exclusive_tiktok_shop_products",
        summary="🏪 Sync EXCLUSIVE_TIKTOK_SHOP Campaign Products",

        responses={
            200: OpenApiResponse(
                description="✅ EXCLUSIVE_TIKTOK_SHOP products synced successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "campaigns_processed": 15,
                            "campaigns_successful": 14,
                            "campaigns_failed": 1,
                            "total_products_saved": 1247,
                            "campaign_type": "EXCLUSIVE_TIKTOK_SHOP",
                            "query_type_filter": "AVAILABLE,JOINED",
                            "status_filter": "UNSPECIFIED",
                            "success_rate": "93.3%"
                        },
                        "message": "Successfully synced products for 14 out of 15 EXCLUSIVE_TIKTOK_SHOP campaigns"
                    }
                }
            )
        }
    )
    def post(self, request):
        """
        🏪 Sync EXCLUSIVE_TIKTOK_SHOP Campaign Products

        Processes only EXCLUSIVE_TIKTOK_SHOP campaigns with specific filtering rules.
        """
        return CampaignHandler().sync_exclusive_tiktok_shop_products(request)


class SyncSellerCampaignsProductsView(APIView):
    """
    Sync products for SELLER_CAMPAIGNS only.

    Uses specific rules: query_type_filter="JOINED", status="ONGOING"
    """
    permission_classes = [AllowAny]

    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_sync_seller_campaigns_products",
        summary="🛍️ Sync SELLER_CAMPAIGNS Products",

        responses={
            200: OpenApiResponse(
                description="✅ SELLER_CAMPAIGNS products synced successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "campaigns_processed": 28,
                            "campaigns_successful": 26,
                            "campaigns_failed": 2,
                            "total_products_saved": 2156,
                            "campaign_type": "SELLER_CAMPAIGNS",
                            "query_type_filter": "MARKETPLACE,JOINED",
                            "status_filter": "READY,UPCOMING,ONGOING,CLOSED",
                            "success_rate": "92.9%"
                        },
                        "message": "Successfully synced products for 26 out of 28 SELLER_CAMPAIGNS"
                    }
                }
            )
        }
    )
    def post(self, request):
        """
        🛍️ Sync SELLER_CAMPAIGNS Products

        Processes only SELLER_CAMPAIGNS with marketplace-specific filtering rules.
        """
        return CampaignHandler().sync_seller_campaigns_products(request)


class SyncGSSellingCampaignsProductsView(APIView):
    """
    Sync products for GS_SELLING_CAMPAIGNS only.

    Uses specific rules: query_type_filter="DEFAULT", status="ONGOING"
    """
    permission_classes = [AllowAny]

    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_sync_gs_selling_campaigns_products",
        summary="🌟 Sync GS_SELLING_CAMPAIGNS Products",

        responses={
            200: OpenApiResponse(
                description="✅ GS_SELLING_CAMPAIGNS products synced successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "campaigns_processed": 12,
                            "campaigns_successful": 11,
                            "campaigns_failed": 1,
                            "total_products_saved": 856,
                            "campaign_type": "GS_SELLING_CAMPAIGNS",
                            "query_type_filter": "DEFAULT",
                            "status_filter": "READY,UPCOMING,ONGOING,CLOSED",
                            "success_rate": "91.7%"
                        },
                        "message": "Successfully synced products for 11 out of 12 GS_SELLING_CAMPAIGNS"
                    }
                }
            )
        }
    )
    def post(self, request):
        """
        🌟 Sync GS_SELLING_CAMPAIGNS Products

        Processes only GS_SELLING_CAMPAIGNS with default filtering rules.
        """
        return CampaignHandler().sync_gs_selling_campaigns_products(request)


class SyncOtherCampaignTypesProductsView(APIView):
    """
    Sync products for MY_CAMPAIGNS campaign type.

    Uses specific rules: query_type_filter="DEFAULT", status="ONGOING"
    """
    permission_classes = [AllowAny]

    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_sync_my_campaigns_products",
        summary="🔄 Sync MY_CAMPAIGNS Products",

        responses={
            200: OpenApiResponse(
                description="✅ MY_CAMPAIGNS products synced successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "campaigns_processed": 8,
                            "campaigns_successful": 7,
                            "campaigns_failed": 1,
                            "total_products_saved": 423,
                            "campaign_types_processed": ["BRAND_CAMPAIGNS", "INFLUENCER_CAMPAIGNS"],
                            "query_type_filter": "DEFAULT",
                            "status_filter": "READY,UPCOMING,ONGOING,CLOSED",
                            "success_rate": "87.5%"
                        },
                        "message": "Successfully synced products for 7 out of 8 other campaign types"
                    }
                }
            )
        }
    )
    def post(self, request):
        """
        🔄 Sync Other Campaign Types Products

        Processes all campaign types not covered by the other 3 specific APIs.
        """
        return CampaignHandler().sync_other_campaign_types_products(request)


class ClearAllCampaignProductsView(APIView):
    """
    Clear all campaign products from the database.

    ⚠️ DESTRUCTIVE OPERATION - This will delete ALL campaign products.
    Use with extreme caution and only for data reset or cleanup purposes.
    """
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_clear_all_campaign_products",
        summary="🗑️ Clear All Campaign Products (DESTRUCTIVE)",

        responses={
            200: OpenApiResponse(
                description="✅ All campaign products cleared successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "products_deleted": 1247,
                            "products_before": 1247,
                            "products_after": 0,
                            "deletion_details": {
                                "tiktok.CampaignProduct": 1247
                            },
                            "table_status": "cleared",
                            "operation": "clear_all_campaign_products",
                            "sequence_reset": True,
                            "sequence_reset_requested": True
                        },
                        "message": "Successfully cleared all campaign products. Deleted 1247 products from the database."
                    }
                }
            ),
            200: OpenApiResponse(
                description="📭 Table was already empty",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "products_deleted": 0,
                            "products_before": 0,
                            "products_after": 0,
                            "table_status": "already_empty",
                            "sequence_reset": False
                        },
                        "message": "Campaign products table was already empty. No action needed."
                    }
                }
            ),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def delete(self, request):
        """
        🗑️ Clear All Campaign Products (DESTRUCTIVE)

        ⚠️ WARNING: This will permanently delete ALL campaign products from the database.
        This action cannot be undone. Use with extreme caution.
        """
        return CampaignHandler().clear_all_campaign_products(request)


class MatchSampleProductsView(APIView):
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_match_sample_products",
        summary="🔍 Match Sample Applications with Campaign Products",

        parameters=[
            OpenApiParameter(
                name='limit',
                type=int,
                location=OpenApiParameter.QUERY,
                description='Optional limit on number of sample applications to process (for testing)',
                required=False,
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="✅ Sample product matching completed successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "matching_result": {
                                "total_sample_apps": 10,
                                "matches_found": 8,
                                "matches_created": 6,
                                "matches_updated": 2,
                                "no_matches": 2,
                                "errors": []
                            },
                            "summary": {
                                "total_sample_applications_processed": 10,
                                "matches_found": 8,
                                "new_matches_created": 6,
                                "existing_matches_updated": 2,
                                "no_matches_found": 2,
                                "errors_count": 0,
                                "success_rate": "80.0%"
                            },
                            "statistics": {
                                "total_matches": 156,
                                "active_matches": 145,
                                "approved_matches": 134,
                                "available_matches": 128,
                                "unique_creators": 23,
                                "unique_campaigns": 45,
                                "unique_shops": 12,
                                "unique_products": 89
                            }
                        },
                        "message": "Sample product matching completed. Processed 10 sample applications, found 8 matches (6 new, 2 updated)."
                    }
                }
            ),
            400: OpenApiResponse(
                description="❌ Bad request - invalid parameters",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {
                            "limit": "Limit must be a valid integer"
                        }
                    }
                }
            ),
            500: OpenApiResponse(
                description="❌ Internal server error - Enhanced error handling active",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {
                            "error": "Sample product matching failed: No campaign products available (API sync may have failed)"
                        },
                        "message": "If this error occurs, check if sync_all_campaign_products completed successfully. Enhanced retry mechanism protects against data loss during API failures.",
                        "suggestion": "Run sync_all_campaign_products API first to ensure campaign product data is available"
                    }
                }
            ),
        },
    )
    def post(self, request):
        """
        🔍 Match Sample Applications with Campaign Products

        Finds matches between sample product IDs (from last 24 hours only) and
        campaign product IDs, creating SampleProductMatch records with creator
        and product details.

        Note: Only processes sample applications detected in the last day.
        """
        return CampaignHandler().match_sample_products(request)


class SyncAllCampaignProductsAsyncView(APIView):
    """
    Trigger asynchronous sync of all campaign products.

    This endpoint starts a background task and returns immediately with a task ID
    to avoid nginx timeout issues.
    """
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_sync_all_campaign_products_async",
        summary="🚀 Sync All Campaign Products (Async)",

        responses={
            200: OpenApiResponse(
                description="✅ Async sync task started successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "task_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                            "status": "started",
                            "message": "Campaign products sync started in background"
                        },
                        "message": "Async sync task started with ID: a1b2c3d4-e5f6-7890-abcd-ef1234567890. Use this ID to check status."
                    }
                }
            ),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def post(self, request):
        return CampaignHandler().sync_all_campaign_products_async(request)


class GetAsyncTaskStatusView(APIView):
    """
    Check the status of an asynchronous task.

    This endpoint allows monitoring background tasks and retrieving their results.
    """
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_get_async_task_status",
        summary="📊 Get Async Task Status",

        parameters=[
            OpenApiParameter(
                name="task_id",
                type=str,
                location=OpenApiParameter.QUERY,
                required=True,
                description="Task ID returned from the async sync endpoint"
            )
        ],
        responses={
            200: OpenApiResponse(
                description="✅ Task status retrieved successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "task_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                            "status": "SUCCESS",
                            "ready": True,
                            "successful": True,
                            "result": {
                                "status": "completed",
                                "total_campaigns": 153,
                                "successful_campaigns": 95,
                                "failed_campaigns": 58,
                                "total_products_saved": 1247,
                                "total_products_updated": 3891,
                                "completed_at": "2024-11-02T14:30:45.123Z"
                            },
                            "traceback": None
                        },
                        "message": "Task a1b2c3d4-e5f6-7890-abcd-ef1234567890 status: SUCCESS"
                    }
                }
            ),
            400: OpenApiResponse(description="Missing or invalid task_id parameter"),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def get(self, request):
        return CampaignHandler().get_async_task_status(request)


class GetBlacklistedCampaignsView(APIView):
    """
    Get blacklisted campaigns that consistently fail on first page.

    This endpoint returns campaigns that have been blacklisted due to
    consistent first-page 504 timeout failures.
    """
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_get_blacklisted_campaigns",
        summary="Get Blacklisted Campaigns",

        responses={
            200: OpenApiResponse(
                description="Blacklisted campaigns retrieved successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "blacklisted_campaigns": {
                                "7510121357611697962": 3,
                                "7566311581215180599": 2
                            },
                            "total_blacklisted": 2,
                            "campaigns_to_skip": 1
                        },
                        "message": "Retrieved 2 blacklisted campaigns (1 will be skipped)."
                    }
                }
            ),
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def get(self, request):
        return CampaignHandler().get_blacklisted_campaigns(request)


class GenerateAffiliateLinkView(APIView):
    """
    Generate TikTok affiliate partner campaign product promotion link.

    This endpoint allows you to generate affiliate links for specific products
    with custom commission rates for testing and manual link generation.
    """
    permission_classes = [AllowAny]
    parser_classes = [JSONParser, FormParser, MultiPartParser]
    serializer_class = GenerateAffiliateLinkSerializer

    @extend_schema(
        tags=["🔗 Affiliate Links"],
        operation_id="generate_affiliate_link",
        summary="🔗 Generate Affiliate Link",

        request=GenerateAffiliateLinkSerializer,
        responses={
            200: OpenApiResponse(description="Affiliate link generated successfully"),
            400: OpenApiResponse(description="Invalid request parameters"),
            500: OpenApiResponse(description="TikTok API error or internal server error")
        }
    )
    def post(self, request):
        """Generate affiliate link for campaign product"""
        start_time = timezone.now()

        try:
            # Debug: Log the incoming request data
            logger.info(f"🔍 Request data: {request.data}")
            logger.info(f"🔍 Request content type: {request.content_type}")

            # Use serializer for validation
            serializer = GenerateAffiliateLinkSerializer(data=request.data)
            if not serializer.is_valid():
                logger.error(f"❌ Validation errors: {serializer.errors}")
                return Response(
                    {
                        "error": "Validation failed",
                        "details": serializer.errors
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Extract validated data
            validated_data = serializer.validated_data
            campaign_id = validated_data['campaign_id']
            product_id = validated_data['product_id']
            commission_rate = validated_data['creator_commission_rate']

            logger.info(f"✅ Validated data - campaign_id: {campaign_id}, product_id: {product_id}, commission_rate: {commission_rate}")



            logger.info(f"🔗 Generating affiliate link for campaign {campaign_id}, product {product_id}")
            logger.info(f"💰 Commission rate: {commission_rate} ({commission_rate/100:.2f}%)")

            # Generate the affiliate link using TikTok API
            from integration.tiktok import PartnerAPI
            partner_api = PartnerAPI()

            api_start_time = timezone.now()
            link_result = partner_api.generate_affiliate_link(
                campaign_id=campaign_id,
                product_id=product_id,
                creator_commission_rate=commission_rate
            )
            api_end_time = timezone.now()
            api_duration = api_end_time - api_start_time

            logger.info(f"✅ TikTok API responded in {api_duration.total_seconds():.2f}s")
            logger.info(f"🔗 Generated link: {link_result['affiliate_link'][:50]}...")

            # Prepare response data
            response_data = {
                'affiliate_link': link_result['affiliate_link'],
                'link_id': link_result.get('link_id', ''),
                'campaign_id': campaign_id,
                'product_id': product_id,
                'creator_commission_rate': commission_rate,
                'commission_percentage': f"{commission_rate/100:.2f}%"
            }

            # Note: Database saving removed as creator/discord_id fields are not needed

            end_time = timezone.now()
            total_duration = end_time - start_time

            return Response({
                "success": True,
                "message": "Affiliate link generated successfully",
                "data": response_data,
                "api_response_time": f"{api_duration.total_seconds():.2f}s",
                "total_response_time": f"{total_duration.total_seconds():.2f}s",
                "generated_at": end_time.isoformat()
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"❌ Affiliate link generation failed: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            return Response(
                {"error": f"Affiliate link generation failed: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class GetAllCampaignsView(APIView):
    """
    API endpoint to get all campaigns from the database.
    Returns campaigns with filtering by campaign type.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_get_all_campaigns",
        summary="🏢 Get All Campaigns",
        parameters=[
            OpenApiParameter(
                name="campaign_type",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by campaign type (all, EXCLUSIVE_TIKTOK_SHOP, GS_SELLING_CAMPAIGNS, SELLER_CAMPAIGNS, MY_CAMPAIGNS)",
                required=False,
                enum=["all", "EXCLUSIVE_TIKTOK_SHOP", "GS_SELLING_CAMPAIGNS", "SELLER_CAMPAIGNS", "MY_CAMPAIGNS"]
            ),
            OpenApiParameter(
                name="limit",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Number of campaigns to return (default: 50, max: 1000)",
                required=False
            ),
            OpenApiParameter(
                name="offset",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Number of campaigns to skip (default: 0)",
                required=False
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="Campaigns retrieved successfully",
                examples=[
                    OpenApiExample(
                        "All Campaigns",
                        value={
                            "success": True,
                            "message": "Campaigns retrieved successfully",
                            "data": {
                                "campaigns": [
                                    {
                                        "campaign_id": "7373988288167036678",
                                        "name": "Black Friday Sale",
                                        "campaign_type": "EXCLUSIVE_TIKTOK_SHOP",
                                        "status": "ONGOING",
                                        "product_count": 156,
                                        "campaign_start_time": 1712941200,
                                        "campaign_end_time": 1715878799,
                                        "campaign_start_date": "2024-04-12",
                                        "campaign_end_date": "2024-05-16"
                                    }
                                ],
                                "total_count": 63,
                                "limit": 100,
                                "offset": 0,
                                "has_more": True,
                                "campaign_type_filter": "all"
                            }
                        }
                    ),
                    OpenApiExample(
                        "Filtered by Campaign Type",
                        value={
                            "success": True,
                            "message": "Campaigns retrieved successfully",
                            "data": {
                                "campaigns": [
                                    {
                                        "campaign_id": "7373988288167036678",
                                        "name": "Exclusive Shop Campaign",
                                        "campaign_type": "EXCLUSIVE_TIKTOK_SHOP",
                                        "status": "ONGOING",
                                        "product_count": 89,
                                        "campaign_start_time": 1712941200,
                                        "campaign_end_time": 1715878799,
                                        "campaign_start_date": "2024-04-12",
                                        "campaign_end_date": "2024-05-16"
                                    }
                                ],
                                "total_count": 15,
                                "limit": 100,
                                "offset": 0,
                                "has_more": False,
                                "campaign_type_filter": "EXCLUSIVE_TIKTOK_SHOP"
                            }
                        }
                    )
                ]
            ),
            400: OpenApiResponse(description="Invalid parameters"),
            500: OpenApiResponse(description="Internal server error")
        }
    )
    def get(self, request):
        try:
            from tiktok.tables.campaigns import Campaign
            from datetime import datetime

            # Get parameters
            limit = int(request.GET.get('limit', 100))
            offset = int(request.GET.get('offset', 0))
            campaign_type = request.GET.get('campaign_type', 'all')

            # Validate parameters
            if limit < 1 or limit > 1000:
                return Response({
                    "success": False,
                    "errors": ["Invalid limit value. Must be between 1 and 1000."],
                    "message": "Invalid request parameters"
                }, status=status.HTTP_400_BAD_REQUEST)

            if offset < 0:
                return Response({
                    "success": False,
                    "errors": ["Invalid offset value. Must be 0 or greater."],
                    "message": "Invalid request parameters"
                }, status=status.HTTP_400_BAD_REQUEST)

            # Build query
            queryset = Campaign.objects.all()

            # Apply campaign type filter
            if campaign_type and campaign_type != 'all':
                # Handle different campaign type names
                if campaign_type == 'EXCLUSIVE TIKTOK SHOP':
                    campaign_type = 'EXCLUSIVE_TIKTOK_SHOP'
                elif campaign_type == 'GS SELLING CAMPAIGNS':
                    campaign_type = 'GS_SELLING_CAMPAIGNS'

                queryset = queryset.filter(campaign_type=campaign_type)

            # Get total count before pagination
            total_count = queryset.count()

            # Apply pagination and ordering
            campaigns = queryset.order_by('-campaign_start_time', '-created_at')[offset:offset + limit]

            # Serialize campaigns
            campaigns_data = []
            for campaign in campaigns:
                # Convert timestamps to readable dates
                def timestamp_to_date(timestamp):
                    if timestamp:
                        try:
                            return datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d')
                        except (ValueError, TypeError):
                            return None
                    return None

                campaign_data = {
                    "campaign_id": campaign.campaign_id,
                    "name": campaign.name,
                    "campaign_type": campaign.campaign_type,
                    "status": campaign.status,
                    "product_count": campaign.product_count,
                    "campaign_start_time": campaign.campaign_start_time,
                    "campaign_end_time": campaign.campaign_end_time,
                    "campaign_start_date": timestamp_to_date(campaign.campaign_start_time),
                    "campaign_end_date": timestamp_to_date(campaign.campaign_end_time),
                    "registration_start_time": campaign.registration_start_time,
                    "registration_end_time": campaign.registration_end_time,
                    "last_synced_at": campaign.last_synced_at.isoformat() if campaign.last_synced_at else None,
                    "created_at": campaign.created_at.isoformat(),
                    "updated_at": campaign.updated_at.isoformat()
                }
                campaigns_data.append(campaign_data)

            # Calculate pagination info
            has_more = (offset + limit) < total_count

            response_data = {
                "campaigns": campaigns_data,
                "total_count": total_count,
                "limit": limit,
                "offset": offset,
                "has_more": has_more,
                "campaign_type_filter": campaign_type,
                "campaign_types_available": ["all", "EXCLUSIVE_TIKTOK_SHOP", "GS_SELLING_CAMPAIGNS", "SELLER_CAMPAIGNS", "MY_CAMPAIGNS"]
            }

            return Response({
                "success": True,
                "message": "Campaigns retrieved successfully",
                "data": response_data
            }, status=status.HTTP_200_OK)

        except ValueError as e:
            return Response({
                "success": False,
                "errors": [f"Invalid parameter value: {str(e)}"],
                "message": "Invalid request parameters"
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"❌ Error in get_all_campaigns: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return Response({
                "success": False,
                "errors": [f"Internal server error: {str(e)}"],
                "message": "Failed to retrieve campaigns"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GetAllCampaignProductsView(APIView):
    """
    API endpoint to get all campaign products from the database.
    Returns all products stored in the campaign_products table with filtering options.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_get_all_campaign_products",
        summary="Get All Campaign Products",

        parameters=[
            OpenApiParameter(
                name="limit",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Number of products to return (default: 50, max: 1000)",
                required=False
            ),
            OpenApiParameter(
                name="offset",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Number of products to skip (default: 0)",
                required=False
            ),
            OpenApiParameter(
                name="campaign_id",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by campaign ID",
                required=False
            ),
            OpenApiParameter(
                name="shop_name",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by shop name",
                required=False
            ),

            OpenApiParameter(
                name="category_id",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by category ID",
                required=False
            ),
            OpenApiParameter(
                name="search",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Search in product names (case-insensitive)",
                required=False
            ),
            OpenApiParameter(
                name="product_id",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by product ID",
                required=False
            ),
            OpenApiParameter(
                name="is_available",
                type=bool,
                location=OpenApiParameter.QUERY,
                description="Filter by availability (true/false)",
                required=False
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="Campaign products retrieved successfully",
                examples=[
                    OpenApiExample(
                        "All Products",
                        value={
                            "success": True,
                            "message": "Campaign products retrieved successfully",
                            "data": {
                                "products": [
                                    {
                                        "id": 1,
                                        "product_id": "1730064726487763199",
                                        "campaign_id": "7373988288167036678",
                                        "name": "Sample Product Name",
                                        "shop_name": "Sample Shop",
                                        "review_status": "APPROVED",
                                        "is_available": True,
                                        "lowest_price_formatted": "USD 25.99"
                                    }
                                ],
                                "total_count": 1247,
                                "limit": 50,
                                "offset": 0,
                                "has_more": True
                            }
                        }
                    ),
                    OpenApiExample(
                        "Search by Product ID",
                        value={
                            "success": True,
                            "message": "Campaign products retrieved successfully",
                            "data": {
                                "products": [
                                    {
                                        "id": 1,
                                        "product_id": "1730064726487763199",
                                        "campaign_id": "7373988288167036678",
                                        "name": "iPhone 15 Pro",
                                        "shop_name": "Apple Store",
                                        "review_status": "APPROVED",
                                        "is_available": True,
                                        "lowest_price_formatted": "USD 999.00"
                                    }
                                ],
                                "total_count": 1,
                                "limit": 50,
                                "offset": 0,
                                "has_more": False,
                                "filters_applied": {
                                    "product_id": "1730064726487763199"
                                }
                            }
                        }
                    )
                ]
            ),
            400: OpenApiResponse(
                description="Invalid parameters",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": ["Invalid limit value. Must be between 1 and 1000."],
                        "message": "Invalid request parameters"
                    }
                }
            ),
            500: OpenApiResponse(
                description="Internal server error",
                examples={
                    "application/json": {
                        "success": False,
                        "error": "Database query failed",
                        "message": "Failed to retrieve campaign products"
                    }
                }
            ),
        },
    )
    def get(self, request):
        """
        🛍️ Get All Campaign Products

        Retrieve all campaign products from the database with optional filtering and pagination.
        """
        start_time = timezone.now()

        try:
            # Import here to avoid circular imports
            from tiktok.tables.campaign_products import CampaignProduct

            # Get query parameters
            limit = int(request.GET.get('limit', 50))
            offset = int(request.GET.get('offset', 0))
            campaign_id = request.GET.get('campaign_id')
            shop_name = request.GET.get('shop_name')
            product_id = request.GET.get('product_id')
            category_id = request.GET.get('category_id')
            search = request.GET.get('search')
            is_available = request.GET.get('is_available')

            # Validate parameters
            if limit < 1 or limit > 1000:
                return Response({
                    "success": False,
                    "errors": ["Invalid limit value. Must be between 1 and 1000."],
                    "message": "Invalid request parameters"
                }, status=status.HTTP_400_BAD_REQUEST)

            if offset < 0:
                return Response({
                    "success": False,
                    "errors": ["Invalid offset value. Must be 0 or greater."],
                    "message": "Invalid request parameters"
                }, status=status.HTTP_400_BAD_REQUEST)

            # Build query
            queryset = CampaignProduct.objects.all()

            # Apply filters
            if campaign_id:
                queryset = queryset.filter(campaign_id=campaign_id)

            if shop_name:
                queryset = queryset.filter(shop_name__icontains=shop_name)

            if product_id:
                queryset = queryset.filter(product_id=product_id)

            # Note: Only APPROVED products are stored in the database

            if category_id:
                queryset = queryset.filter(category_id=category_id)

            if search:
                queryset = queryset.filter(name__icontains=search)

            if is_available is not None:
                is_available_bool = is_available.lower() in ['true', '1', 'yes']
                queryset = queryset.filter(is_available=is_available_bool)

            # Get total count before pagination
            total_count = queryset.count()

            # Apply pagination
            products = queryset.order_by('-created_at')[offset:offset + limit]

            # Serialize products
            products_data = []
            for product in products:
                # Convert commission rates from integers to percentages
                def rate_to_percentage(rate):
                    return round(rate / 100.0, 2) if rate is not None else None

                product_data = {
                    "id": product.id,
                    "product_id": product.product_id,
                    "campaign_id": product.campaign_id,
                    "name": product.name,
                    "shop_name": product.shop_name,
                    "main_image_url": product.main_image_url,
                    "product_description": product.product_description,
                    "category_id": product.category_id,
                    "category_name": product.category_name,
                    "review_status": product.review_status,
                    "is_available": product.is_available,
                    "lowest_price_amount": product.lowest_price_amount,
                    "lowest_price_currency": product.lowest_price_currency,
                    "highest_price_amount": product.highest_price_amount,
                    "highest_price_currency": product.highest_price_currency,
                    "lowest_price_formatted": product.lowest_price_formatted,
                    "inventory": product.inventory,
                    "product_sales": product.product_sales,
                    "sample_quota": product.sample_quota,
                    "total_commission_rate": rate_to_percentage(product.total_commission_rate),
                    "creator_commission_rate": rate_to_percentage(product.creator_commission_rate),
                    "partner_commission_rate": rate_to_percentage(product.partner_commission_rate),
                    "open_collaboration_commission_rate": rate_to_percentage(product.open_collaboration_commission_rate),
                    "calculated_commission_rate": rate_to_percentage(product.calculated_commission_rate) if hasattr(product, 'calculated_commission_rate') and product.calculated_commission_rate else None,
                    "affiliate_link": product.affiliate_link,  # Direct from CampaignProduct table
                    "affiliate_link_generated_at": product.affiliate_link_generated_at.isoformat() if product.affiliate_link_generated_at else None,
                    "created_at": product.created_at.isoformat(),
                    "updated_at": product.updated_at.isoformat(),
                    "last_synced_at": product.last_synced_at.isoformat(),
                }
                products_data.append(product_data)

            # Calculate pagination info
            has_next = (offset + limit) < total_count
            has_previous = offset > 0

            end_time = timezone.now()
            response_time = end_time - start_time

            logger.info(f"📊 Retrieved {len(products_data)} campaign products (total: {total_count}) in {response_time.total_seconds():.2f}s")

            return Response({
                "success": True,
                "message": "Campaign products retrieved successfully",
                "data": {
                    "products": products_data,
                    "pagination": {
                        "total": total_count,
                        "limit": limit,
                        "offset": offset,
                        "has_next": has_next,
                        "has_previous": has_previous,
                        "returned": len(products_data)
                    }
                },
                "response_time": f"{response_time.total_seconds():.2f}s"
            }, status=status.HTTP_200_OK)

        except ValueError as e:
            logger.error(f"❌ Parameter validation error: {str(e)}")
            return Response({
                "success": False,
                "errors": [f"Invalid parameter: {str(e)}"],
                "message": "Invalid request parameters"
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.error(f"❌ Failed to retrieve campaign products: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            return Response({
                "success": False,
                "error": f"Database query failed: {str(e)}",
                "message": "Failed to retrieve campaign products"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GetCampaignProductsWithAffiliateLinkView(APIView):
    """
    API endpoint to get campaign products that have valid affiliate links.
    Returns only products with a valid affiliate_link field (not null/empty).
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_get_campaign_products_with_affiliate_link",
        summary="Get Campaign Products with Affiliate Links",
        description="""
        **Returns only products that have a valid affiliate link.**

        Use this endpoint when you need:
        - Products ready for showcase (have affiliate links)
        - Products that can be shared directly with creators

        Affiliate links look like: `https://affiliate-us.tiktok.com/api/v1/share/AJHu8y0OFUK4`
        """,
        parameters=[
            OpenApiParameter(
                name="limit",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Number of products to return (default: 50, max: 1000)",
                required=False
            ),
            OpenApiParameter(
                name="offset",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Number of products to skip (default: 0)",
                required=False
            ),
            OpenApiParameter(
                name="campaign_id",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by campaign ID",
                required=False
            ),
            OpenApiParameter(
                name="shop_name",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by shop name",
                required=False
            ),
            OpenApiParameter(
                name="category_id",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by single category ID (use category_ids for multiple)",
                required=False
            ),
            OpenApiParameter(
                name="category_ids",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by multiple category IDs (comma-separated). Example: 601226,601227,601228",
                required=False
            ),
            OpenApiParameter(
                name="category_names",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by multiple category names (comma-separated). Example: Ab Training,Acne Treatments,Activity Books",
                required=False
            ),
            OpenApiParameter(
                name="commission_range",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by commission rate range. Options: 'above_30' (>30%), 'below_15' (≤15%), '16_to_25' (16%-25%), '26_to_30' (26%-30%)",
                required=False,
                enum=['above_30', 'below_15', '16_to_25', '26_to_30']
            ),
            OpenApiParameter(
                name="search",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Search in product names (case-insensitive)",
                required=False
            ),
            OpenApiParameter(
                name="product_id",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by product ID",
                required=False
            ),
            OpenApiParameter(
                name="is_available",
                type=bool,
                location=OpenApiParameter.QUERY,
                description="Filter by availability (true/false)",
                required=False
            ),
            OpenApiParameter(
                name="bonus_commission_only",
                type=bool,
                location=OpenApiParameter.QUERY,
                description="Filter products with bonus commission (calculated_commission_rate > open_collaboration_commission_rate)",
                required=False
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="Campaign products with affiliate links retrieved successfully",
                examples=[
                    OpenApiExample(
                        "Products with Affiliate Links",
                        value={
                            "success": True,
                            "message": "Campaign products with affiliate links retrieved successfully",
                            "data": {
                                "products": [
                                    {
                                        "id": 1,
                                        "product_id": "1730064726487763199",
                                        "campaign_id": "7373988288167036678",
                                        "name": "Sample Product Name",
                                        "shop_name": "Sample Shop",
                                        "affiliate_link": "https://affiliate-us.tiktok.com/api/v1/share/AJHu8y0OFUK4",
                                        "affiliate_link_generated_at": "2026-02-18T12:00:00Z",
                                        "is_available": True,
                                        "lowest_price_formatted": "USD 25.99"
                                    }
                                ],
                                "pagination": {
                                    "total": 1247,
                                    "limit": 50,
                                    "offset": 0,
                                    "has_next": True,
                                    "has_previous": False,
                                    "returned": 50
                                }
                            }
                        }
                    )
                ]
            ),
            400: OpenApiResponse(
                description="Invalid parameters",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": ["Invalid limit value. Must be between 1 and 1000."],
                        "message": "Invalid request parameters"
                    }
                }
            ),
            500: OpenApiResponse(
                description="Internal server error",
                examples={
                    "application/json": {
                        "success": False,
                        "error": "Database query failed",
                        "message": "Failed to retrieve campaign products"
                    }
                }
            ),
        },
    )
    def get(self, request):
        """
        🔗 Get Campaign Products with Affiliate Links

        Retrieve campaign products that have valid affiliate links.
        Only returns products where affiliate_link is not null/empty.
        """
        start_time = timezone.now()

        try:
            from tiktok.tables.campaign_products import CampaignProduct

            # Get query parameters
            limit = int(request.GET.get('limit', 50))
            offset = int(request.GET.get('offset', 0))
            campaign_id = request.GET.get('campaign_id')
            shop_name = request.GET.get('shop_name')
            product_id = request.GET.get('product_id')
            category_id = request.GET.get('category_id')
            category_ids = request.GET.get('category_ids')  # Multiple category IDs
            category_names = request.GET.get('category_names')  # Multiple category names
            commission_range = request.GET.get('commission_range')  # Commission filter
            bonus_commission_only = request.GET.get('bonus_commission_only')  # Bonus commission filter
            search = request.GET.get('search')
            is_available = request.GET.get('is_available')

            # Validate parameters
            if limit < 1 or limit > 1000:
                return Response({
                    "success": False,
                    "errors": ["Invalid limit value. Must be between 1 and 1000."],
                    "message": "Invalid request parameters"
                }, status=status.HTTP_400_BAD_REQUEST)

            if offset < 0:
                return Response({
                    "success": False,
                    "errors": ["Invalid offset value. Must be 0 or greater."],
                    "message": "Invalid request parameters"
                }, status=status.HTTP_400_BAD_REQUEST)

            # Build query - ONLY products with valid affiliate links
            queryset = CampaignProduct.objects.filter(
                affiliate_link__isnull=False
            ).exclude(
                affiliate_link=""
            )

            # Apply additional filters
            if campaign_id:
                queryset = queryset.filter(campaign_id=campaign_id)

            if shop_name:
                queryset = queryset.filter(shop_name__icontains=shop_name)

            if product_id:
                queryset = queryset.filter(product_id=product_id)

            # Category filters (single or multiple)
            if category_ids:
                # Multiple category IDs (comma-separated)
                cat_id_list = [c.strip() for c in category_ids.split(',') if c.strip()]
                if cat_id_list:
                    queryset = queryset.filter(category_id__in=cat_id_list)
            elif category_id:
                # Single category ID (backward compatible)
                queryset = queryset.filter(category_id=category_id)

            if category_names:
                # Multiple category names (comma-separated, case-insensitive)
                from django.db.models import Q
                cat_name_list = [c.strip() for c in category_names.split(',') if c.strip()]
                if cat_name_list:
                    name_filter = Q()
                    for cat_name in cat_name_list:
                        name_filter |= Q(category_name__iexact=cat_name)
                    queryset = queryset.filter(name_filter)

            # Commission rate range filter
            # Database stores commission as integers (e.g., 3000 = 30.00%)
            if commission_range:
                if commission_range == 'above_30':
                    # >30% means > 3000 in database
                    queryset = queryset.filter(calculated_commission_rate__gt=3000)
                elif commission_range == 'below_15':
                    # ≤15% means ≤ 1500 in database
                    queryset = queryset.filter(calculated_commission_rate__lte=1500)
                elif commission_range == '16_to_25':
                    # 16%-25% means 1600-2500 in database
                    queryset = queryset.filter(
                        calculated_commission_rate__gte=1600,
                        calculated_commission_rate__lte=2500
                    )
                elif commission_range == '26_to_30':
                    # 26%-30% means 2600-3000 in database
                    queryset = queryset.filter(
                        calculated_commission_rate__gte=2600,
                        calculated_commission_rate__lte=3000
                    )

            if search:
                queryset = queryset.filter(name__icontains=search)

            if is_available is not None:
                is_available_bool = is_available.lower() in ['true', '1', 'yes']
                queryset = queryset.filter(is_available=is_available_bool)

            # Bonus commission filter - products where calculated_commission_rate > open_collaboration_commission_rate
            if bonus_commission_only and bonus_commission_only.lower() in ['true', '1', 'yes']:
                from django.db.models import F
                queryset = queryset.filter(
                    calculated_commission_rate__isnull=False,
                    open_collaboration_commission_rate__isnull=False,
                    calculated_commission_rate__gt=F('open_collaboration_commission_rate')
                )

            # Get total count before pagination
            total_count = queryset.count()

            # Apply pagination
            products = queryset.order_by('-affiliate_link_generated_at')[offset:offset + limit]

            # Serialize products
            products_data = []
            for product in products:
                def rate_to_percentage(rate):
                    return round(rate / 100.0, 2) if rate is not None else None

                product_data = {
                    "id": product.id,
                    "product_id": product.product_id,
                    "campaign_id": product.campaign_id,
                    "name": product.name,
                    "shop_name": product.shop_name,
                    "main_image_url": product.main_image_url,
                    "product_description": product.product_description,
                    "category_id": product.category_id,
                    "category_name": product.category_name,
                    "review_status": product.review_status,
                    "is_available": product.is_available,
                    "lowest_price_amount": product.lowest_price_amount,
                    "lowest_price_currency": product.lowest_price_currency,
                    "highest_price_amount": product.highest_price_amount,
                    "highest_price_currency": product.highest_price_currency,
                    "lowest_price_formatted": product.lowest_price_formatted,
                    "inventory": product.inventory,
                    "product_sales": product.product_sales,
                    "sample_quota": product.sample_quota,
                    "total_commission_rate": rate_to_percentage(product.total_commission_rate),
                    "creator_commission_rate": rate_to_percentage(product.creator_commission_rate),
                    "partner_commission_rate": rate_to_percentage(product.partner_commission_rate),
                    "open_collaboration_commission_rate": rate_to_percentage(product.open_collaboration_commission_rate),
                    "calculated_commission_rate": rate_to_percentage(product.calculated_commission_rate) if hasattr(product, 'calculated_commission_rate') and product.calculated_commission_rate else None,
                    "affiliate_link": product.affiliate_link,
                    "affiliate_link_generated_at": product.affiliate_link_generated_at.isoformat() if product.affiliate_link_generated_at else None,
                    "created_at": product.created_at.isoformat(),
                    "updated_at": product.updated_at.isoformat(),
                    "last_synced_at": product.last_synced_at.isoformat(),
                }
                products_data.append(product_data)

            # Calculate pagination info
            has_next = (offset + limit) < total_count
            has_previous = offset > 0

            end_time = timezone.now()
            response_time = end_time - start_time

            logger.info(f"🔗 Retrieved {len(products_data)} products with affiliate links (total: {total_count}) in {response_time.total_seconds():.2f}s")

            return Response({
                "success": True,
                "message": "Campaign products with affiliate links retrieved successfully",
                "data": {
                    "products": products_data,
                    "pagination": {
                        "total": total_count,
                        "limit": limit,
                        "offset": offset,
                        "has_next": has_next,
                        "has_previous": has_previous,
                        "returned": len(products_data)
                    }
                },
                "response_time": f"{response_time.total_seconds():.2f}s"
            }, status=status.HTTP_200_OK)

        except ValueError as e:
            logger.error(f"❌ Parameter validation error: {str(e)}")
            return Response({
                "success": False,
                "errors": [f"Invalid parameter: {str(e)}"],
                "message": "Invalid request parameters"
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.error(f"❌ Failed to retrieve campaign products with affiliate links: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            return Response({
                "success": False,
                "error": f"Database query failed: {str(e)}",
                "message": "Failed to retrieve campaign products"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CleanupDuplicateCampaignProductsView(APIView):
    """
    API endpoint to clean up duplicate campaign products.

    Removes duplicate products with the same product_id, keeping:
    - Most recent records (by last_synced_at)
    - Higher commission rates when rates differ
    """
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_cleanup_duplicate_campaign_products",
        summary="🧹 Clean Up Duplicate Campaign Products",
        parameters=[
            OpenApiParameter(
                name="dry_run",
                type=bool,
                location=OpenApiParameter.QUERY,
                description="If true, shows what would be deleted without actually deleting (default: false)",
                required=False,
            ),
            OpenApiParameter(
                name="limit",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Maximum number of product groups to process (default: no limit)",
                required=False,
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="✅ Cleanup completed successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Campaign products cleanup completed successfully",
                        "data": {
                            "total_product_groups": 1250,
                            "duplicate_groups_found": 45,
                            "records_deleted": 67,
                            "records_kept": 78,
                            "dry_run": False,
                            "cleanup_summary": [
                                {
                                    "product_id": "1729424049650962861",
                                    "total_records": 3,
                                    "kept": 2,
                                    "deleted": 1,
                                    "kept_records": [
                                        {"campaign_id": "7507339826610685739", "commission_rate": "27.00%", "last_synced": "2025-11-06T07:21:00Z"},
                                        {"campaign_id": "7566397886810130190", "commission_rate": "19.00%", "last_synced": "2025-11-06T07:15:00Z"}
                                    ],
                                    "deleted_records": [
                                        {"campaign_id": "7563520193774700301", "commission_rate": "23.00%", "last_synced": "2025-11-03T00:37:00Z"}
                                    ]
                                }
                            ]
                        }
                    }
                }
            ),
            400: OpenApiResponse(description="Invalid request parameters"),
            500: OpenApiResponse(description="Cleanup operation failed")
        }
    )
    def post(self, request):
        """Clean up duplicate campaign products."""
        return CampaignHandler().cleanup_duplicate_campaign_products(request)


class CleanupClosedCampaignProductsView(APIView):
    """
    API endpoint to clean up campaign products from CLOSED campaigns.

    CLOSED campaigns are no longer active, so their products should be removed
    to keep the database clean and avoid processing ended campaigns.
    """
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_cleanup_closed_campaign_products",
        summary="Clean Up CLOSED Campaign Products",
        parameters=[
            OpenApiParameter(
                name='dry_run',
                type=bool,
                location=OpenApiParameter.QUERY,
                description='If true, only show what would be deleted without actually deleting (default: true)',
                default=True
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="CLOSED campaign products cleanup completed successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "closed_campaigns_found": 15,
                            "products_deleted": 1250,
                            "dry_run": False,
                            "processing_time": "2.45s",
                            "closed_campaign_ids": [
                                "7493478275915876139",
                                "7493419715589408555",
                                "7491987604664436526"
                            ],
                            "message": "Deleted 1250 products from 15 CLOSED campaigns"
                        },
                        "message": "CLOSED campaign products cleanup completed successfully"
                    }
                }
            ),
            500: OpenApiResponse(description="Cleanup operation failed")
        }
    )
    def post(self, request):
        """Clean up campaign products from CLOSED campaigns."""
        return CampaignHandler().cleanup_closed_campaign_products(request)


class CleanupClosedCampaignsView(APIView):
    """
    API endpoint to clean up CLOSED campaigns from the campaigns table.

    CLOSED campaigns are no longer active, so they can be removed
    to keep the database clean and reduce storage overhead.
    """
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_cleanup_closed_campaigns",
        summary="Clean Up CLOSED Campaigns",
        parameters=[
            OpenApiParameter(
                name='dry_run',
                type=bool,
                location=OpenApiParameter.QUERY,
                description='If true, only show what would be deleted without actually deleting (default: true)',
                default=True
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="CLOSED campaigns cleanup completed successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "campaigns_deleted": 25,
                            "dry_run": False,
                            "processing_time": "1.23s",
                            "sample_campaigns": [
                                {
                                    "campaign_id": "7493478275915876139",
                                    "name": "Black Friday Electronics Sale",
                                    "campaign_end_time": 1699142400
                                },
                                {
                                    "campaign_id": "7493419715589408555",
                                    "name": "Holiday Fashion Campaign",
                                    "campaign_end_time": 1699228800
                                }
                            ],
                            "message": "Deleted 25 CLOSED campaigns"
                        },
                        "message": "CLOSED campaigns cleanup completed successfully"
                    }
                }
            ),
            500: OpenApiResponse(description="Cleanup operation failed")
        }
    )
    def post(self, request):
        """Clean up CLOSED campaigns from the campaigns table."""
        return CampaignHandler().cleanup_closed_campaigns(request)


class CleanupAllClosedDataView(APIView):
    """
    API endpoint for comprehensive cleanup of all CLOSED campaign data.

    This endpoint performs both CLOSED campaign products cleanup and
    CLOSED campaigns cleanup in a single operation.
    """
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_cleanup_all_closed_data",
        summary="Comprehensive CLOSED Data Cleanup",
        parameters=[
            OpenApiParameter(
                name='dry_run',
                type=bool,
                location=OpenApiParameter.QUERY,
                description='If true, only show what would be deleted without actually deleting (default: true)',
                default=True
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="Comprehensive CLOSED campaign data cleanup completed successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "products_cleanup": {
                                "closed_campaigns_found": 15,
                                "products_deleted": 1250,
                                "dry_run": False,
                                "processing_time": "2.45s"
                            },
                            "campaigns_cleanup": {
                                "campaigns_deleted": 15,
                                "dry_run": False,
                                "processing_time": "0.78s"
                            },
                            "summary": {
                                "total_products_deleted": 1250,
                                "total_campaigns_deleted": 15,
                                "dry_run": False,
                                "total_processing_time": "3.23s"
                            }
                        },
                        "message": "Comprehensive CLOSED campaign data cleanup completed successfully"
                    }
                }
            ),
            500: OpenApiResponse(description="Cleanup operation failed")
        }
    )
    def post(self, request):
        """Perform comprehensive cleanup of all CLOSED campaign data."""
        return CampaignHandler().cleanup_all_closed_data(request)


class SyncSingleCampaignProductsView(APIView):
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_sync_single_campaign_products",
        summary="🔄 Sync Single Campaign Products (All Pages)",
        parameters=[
            OpenApiParameter(
                name="campaign_id",
                type=str,
                location=OpenApiParameter.QUERY,
                description="TikTok campaign ID to sync products for",
                required=True
            ),
            OpenApiParameter(
                name="include_products",
                type=bool,
                location=OpenApiParameter.QUERY,
                description="Include detailed product information in response (default: true)",
                required=False
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="✅ Campaign products sync completed successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "campaign_id": "7493419715589408555",
                            "sync_result": {
                                "total_pages_processed": 8,
                                "total_products_found": 156,
                                "products_saved": 23,
                                "products_updated": 133,
                                "processing_time_seconds": 45.2
                            },
                            "tiktok_api_info": {
                                "request_id": "202203070749000101890810281E8C70B7",
                                "total_pages": 8
                            },
                            "products_sample": [
                                {
                                    "product_id": "1234567890",
                                    "title": "Sample Product",
                                    "price": "$29.99",
                                    "commission_rate": "15%",
                                    "status": "updated"
                                }
                            ]
                        },
                        "message": "Campaign 7493419715589408555 products sync completed. Processed 8 pages, found 156 products, saved 23 new, updated 133 existing."
                    }
                }
            ),
            400: OpenApiResponse(
                description="❌ Invalid campaign ID or parameters",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {
                            "campaign_id": "Campaign ID is required"
                        }
                    }
                }
            ),
            404: OpenApiResponse(
                description="❌ Campaign not found",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {
                            "campaign_id": "Campaign 7493419715589408555 not found in database"
                        }
                    }
                }
            ),
            500: OpenApiResponse(
                description="❌ TikTok API error or internal server error",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {
                            "error": "TikTok API error: 504 Gateway Timeout on page 3"
                        }
                    }
                }
            )
        }
    )
    def post(self, request):
        """
        Sync all products for a single campaign with detailed debugging information.
        """
        return CampaignHandler().sync_single_campaign_products(request)


class TimeoutCampaignsListView(APIView):
    """
    API endpoint to list campaigns that have experienced timeout errors.

    This endpoint helps identify problematic campaigns that need special handling
    and allows for targeted retry strategies.
    """

    permission_classes = [AllowAny]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    @extend_schema(
        summary="📊 List Timeout Campaigns",
        parameters=[
            OpenApiParameter(
                name="status",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by status (ACTIVE, RESOLVED, BLACKLISTED, INVESTIGATING)",
                required=False,
                enum=["ACTIVE", "RESOLVED", "BLACKLISTED", "INVESTIGATING"]
            ),
            OpenApiParameter(
                name="min_failures",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Minimum failure count (default: 1)",
                required=False
            ),
            OpenApiParameter(
                name="timeout_type",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by timeout type",
                required=False,
                enum=["FIRST_PAGE", "PAGINATION", "CONNECTION", "READ_TIMEOUT"]
            ),
            OpenApiParameter(
                name="campaign_type",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by campaign type (e.g., EXCLUSIVE_TIKTOK_SHOP)",
                required=False
            ),
            OpenApiParameter(
                name="limit",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Number of results to return (default: 50, max: 500)",
                required=False
            ),
            OpenApiParameter(
                name="offset",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Pagination offset (default: 0)",
                required=False
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="✅ Timeout campaigns retrieved successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "timeout_campaigns": [
                                {
                                    "id": 1,
                                    "campaign_id": "7493478275915876139",
                                    "campaign_name": "Black Friday Electronics Sale",
                                    "timeout_type": "FIRST_PAGE",
                                    "failure_count": 3,
                                    "status": "ACTIVE",
                                    "last_timeout_at": "2025-11-19T10:30:00Z",
                                    "first_timeout_at": "2025-11-15T08:15:00Z",
                                    "page_number": 1,
                                    "page_size": 50,
                                    "products_retrieved": 0,
                                    "http_status_code": 504,
                                    "campaign_type": "EXCLUSIVE_TIKTOK_SHOP",
                                    "estimated_product_count": 15000,
                                    "days_since_first_timeout": 4,
                                    "is_problematic": True
                                }
                            ],
                            "statistics": {
                                "total_timeout_campaigns": 25,
                                "active_campaigns": 18,
                                "resolved_campaigns": 5,
                                "blacklisted_campaigns": 2,
                                "by_timeout_type": {
                                    "FIRST_PAGE": 12,
                                    "PAGINATION": 13
                                },
                                "by_campaign_type": {
                                    "EXCLUSIVE_TIKTOK_SHOP": 20,
                                    "MY_CAMPAIGNS": 3,
                                    "SELLER_CAMPAIGNS": 2
                                }
                            },
                            "pagination": {
                                "total": 25,
                                "limit": 50,
                                "offset": 0,
                                "has_next": False,
                                "has_previous": False,
                                "returned": 25
                            }
                        },
                        "message": "Retrieved 25 timeout campaigns"
                    }
                }
            ),
            400: OpenApiResponse(
                description="❌ Invalid request parameters",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": ["Invalid limit value. Must be between 1 and 500."],
                        "message": "Invalid request parameters"
                    }
                }
            )
        },
        tags=["TikTok Campaigns"]
    )
    def get(self, request):
        """
        List campaigns that have experienced timeout errors.
        """
        start_time = timezone.now()

        try:
            # Get query parameters
            status_filter = request.GET.get('status')
            min_failures = int(request.GET.get('min_failures', 1))
            timeout_type = request.GET.get('timeout_type')
            campaign_type = request.GET.get('campaign_type')
            limit = int(request.GET.get('limit', 50))
            offset = int(request.GET.get('offset', 0))

            # Validate parameters
            if limit < 1 or limit > 500:
                return Response({
                    "success": False,
                    "errors": ["Invalid limit value. Must be between 1 and 500."],
                    "message": "Invalid request parameters"
                }, status=status.HTTP_400_BAD_REQUEST)

            if min_failures < 1:
                return Response({
                    "success": False,
                    "errors": ["Invalid min_failures value. Must be at least 1."],
                    "message": "Invalid request parameters"
                }, status=status.HTTP_400_BAD_REQUEST)

            # Build queryset with filters
            queryset = TimeoutCampaign.objects.all()

            if status_filter:
                queryset = queryset.filter(status=status_filter)

            if min_failures > 1:
                queryset = queryset.filter(failure_count__gte=min_failures)

            if timeout_type:
                queryset = queryset.filter(timeout_type=timeout_type)

            if campaign_type:
                queryset = queryset.filter(campaign_type=campaign_type)

            # Get total count before pagination
            total_count = queryset.count()

            # Apply ordering and pagination
            timeout_campaigns = queryset.order_by('-failure_count', '-last_timeout_at')[offset:offset + limit]

            # Serialize timeout campaigns
            campaigns_data = []
            for tc in timeout_campaigns:
                campaigns_data.append({
                    "id": tc.id,
                    "campaign_id": tc.campaign_id,
                    "campaign_name": tc.campaign_name,
                    "timeout_type": tc.timeout_type,
                    "failure_count": tc.failure_count,
                    "status": tc.status,
                    "last_timeout_at": tc.last_timeout_at.isoformat() if tc.last_timeout_at else None,
                    "first_timeout_at": tc.first_timeout_at.isoformat() if tc.first_timeout_at else None,
                    "page_number": tc.page_number,
                    "page_size": tc.page_size,
                    "products_retrieved": tc.products_retrieved,
                    "http_status_code": tc.http_status_code,
                    "campaign_type": tc.campaign_type,
                    "estimated_product_count": tc.estimated_product_count,
                    "last_successful_sync_at": tc.last_successful_sync_at.isoformat() if tc.last_successful_sync_at else None,
                    "last_successful_product_count": tc.last_successful_product_count,
                    "days_since_first_timeout": tc.days_since_first_timeout,
                    "is_problematic": tc.is_problematic,
                    "notes": tc.notes,
                    "error_message": tc.error_message[:200] + "..." if len(tc.error_message) > 200 else tc.error_message
                })

            # Calculate statistics
            all_timeout_campaigns = TimeoutCampaign.objects.all()
            statistics = {
                "total_timeout_campaigns": all_timeout_campaigns.count(),
                "active_campaigns": all_timeout_campaigns.filter(status='ACTIVE').count(),
                "resolved_campaigns": all_timeout_campaigns.filter(status='RESOLVED').count(),
                "blacklisted_campaigns": all_timeout_campaigns.filter(status='BLACKLISTED').count(),
                "investigating_campaigns": all_timeout_campaigns.filter(status='INVESTIGATING').count(),
                "by_timeout_type": {},
                "by_campaign_type": {},
                "high_failure_campaigns": all_timeout_campaigns.filter(failure_count__gte=5).count(),
                "recent_timeouts": all_timeout_campaigns.filter(
                    last_timeout_at__gte=timezone.now() - timezone.timedelta(days=7)
                ).count()
            }

            # Timeout type breakdown
            for timeout_type_choice in ['FIRST_PAGE', 'PAGINATION', 'CONNECTION', 'READ_TIMEOUT']:
                count = all_timeout_campaigns.filter(timeout_type=timeout_type_choice).count()
                if count > 0:
                    statistics["by_timeout_type"][timeout_type_choice] = count

            # Campaign type breakdown
            campaign_types = all_timeout_campaigns.values_list('campaign_type', flat=True).distinct()
            for ct in campaign_types:
                if ct:
                    statistics["by_campaign_type"][ct] = all_timeout_campaigns.filter(campaign_type=ct).count()

            # Calculate pagination info
            has_next = (offset + limit) < total_count
            has_previous = offset > 0

            end_time = timezone.now()
            response_time = end_time - start_time

            logger.info(f"📊 Retrieved {len(campaigns_data)} timeout campaigns (total: {total_count}) in {response_time.total_seconds():.2f}s")

            return Response({
                "success": True,
                "message": f"Retrieved {len(campaigns_data)} timeout campaigns",
                "data": {
                    "timeout_campaigns": campaigns_data,
                    "statistics": statistics,
                    "pagination": {
                        "total": total_count,
                        "limit": limit,
                        "offset": offset,
                        "has_next": has_next,
                        "has_previous": has_previous,
                        "returned": len(campaigns_data)
                    }
                },
                "response_time": f"{response_time.total_seconds():.2f}s"
            }, status=status.HTTP_200_OK)

        except ValueError as ve:
            logger.error(f"❌ Invalid parameter in timeout campaigns list: {ve}")
            return Response({
                "success": False,
                "errors": [f"Invalid parameter: {str(ve)}"],
                "message": "Invalid request parameters"
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.error(f"❌ Error retrieving timeout campaigns: {e}")
            return Response({
                "success": False,
                "errors": [str(e)],
                "message": "Failed to retrieve timeout campaigns"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RetryTimeoutCampaignsView(APIView):
    """
    API endpoint to retry syncing products for campaigns that have experienced timeout errors.

    This endpoint allows targeted retry of problematic campaigns with optimized settings.
    """

    permission_classes = [AllowAny]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    @extend_schema(
        summary="🔄 Retry Timeout Campaigns",
        parameters=[
            OpenApiParameter(
                name="status",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Only retry campaigns with this status (default: ACTIVE)",
                required=False,
                enum=["ACTIVE", "RESOLVED", "BLACKLISTED", "INVESTIGATING"]
            ),
            OpenApiParameter(
                name="max_failures",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Only retry campaigns with failures <= this number (default: 10)",
                required=False
            ),
            OpenApiParameter(
                name="campaign_ids",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Comma-separated list of specific campaign IDs to retry",
                required=False
            ),
            OpenApiParameter(
                name="limit",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Maximum number of campaigns to retry (default: 10, max: 50)",
                required=False
            ),
            OpenApiParameter(
                name="force_small_pages",
                type=bool,
                location=OpenApiParameter.QUERY,
                description="Force use of small page sizes (default: true)",
                required=False
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="✅ Timeout campaigns retry completed",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "retry_summary": {
                                "campaigns_attempted": 5,
                                "campaigns_successful": 3,
                                "campaigns_failed": 2,
                                "total_products_synced": 1250,
                                "campaigns_resolved": 2,
                                "campaigns_still_problematic": 3
                            },
                            "campaign_results": [
                                {
                                    "campaign_id": "7493478275915876139",
                                    "status": "SUCCESS",
                                    "products_synced": 450,
                                    "previous_failures": 3,
                                    "retry_strategy": "small_pages_20",
                                    "duration_seconds": 45.2,
                                    "now_resolved": True
                                },
                                {
                                    "campaign_id": "7493419715589408555",
                                    "status": "TIMEOUT",
                                    "products_synced": 0,
                                    "previous_failures": 4,
                                    "retry_strategy": "small_pages_15",
                                    "error": "504 timeout on page 1",
                                    "now_resolved": False
                                }
                            ],
                            "recommendations": [
                                "Campaign 7493419715589408555 should be investigated manually",
                                "Consider blacklisting campaigns with 5+ consecutive failures"
                            ]
                        },
                        "message": "Retry completed: 3/5 campaigns successful"
                    }
                }
            ),
            400: OpenApiResponse(
                description="❌ Invalid request parameters",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": ["Invalid limit value. Must be between 1 and 50."],
                        "message": "Invalid request parameters"
                    }
                }
            )
        },
        tags=["TikTok Campaigns"]
    )
    def post(self, request):
        """
        Retry syncing products for timeout campaigns.
        """
        start_time = timezone.now()

        try:
            # Get query parameters
            status_filter = request.GET.get('status', 'ACTIVE')
            max_failures = int(request.GET.get('max_failures', 10))
            campaign_ids_param = request.GET.get('campaign_ids')
            limit = int(request.GET.get('limit', 10))
            force_small_pages = request.GET.get('force_small_pages', 'true').lower() == 'true'

            # Validate parameters
            if limit < 1 or limit > 50:
                return Response({
                    "success": False,
                    "errors": ["Invalid limit value. Must be between 1 and 50."],
                    "message": "Invalid request parameters"
                }, status=status.HTTP_400_BAD_REQUEST)

            # Build queryset for timeout campaigns to retry
            queryset = TimeoutCampaign.objects.all()

            if campaign_ids_param:
                # Specific campaign IDs requested
                campaign_ids = [cid.strip() for cid in campaign_ids_param.split(',') if cid.strip()]
                queryset = queryset.filter(campaign_id__in=campaign_ids)
            else:
                # Filter by status and failure count
                queryset = queryset.filter(status=status_filter)
                if max_failures > 0:
                    queryset = queryset.filter(failure_count__lte=max_failures)

            # Get campaigns to retry (ordered by failure count - try easier ones first)
            timeout_campaigns = queryset.order_by('failure_count', '-last_timeout_at')[:limit]

            if not timeout_campaigns:
                return Response({
                    "success": True,
                    "message": "No timeout campaigns found matching the criteria",
                    "data": {
                        "retry_summary": {
                            "campaigns_attempted": 0,
                            "campaigns_successful": 0,
                            "campaigns_failed": 0,
                            "total_products_synced": 0,
                            "campaigns_resolved": 0,
                            "campaigns_still_problematic": 0
                        },
                        "campaign_results": [],
                        "recommendations": ["No campaigns to retry with current filters"]
                    }
                }, status=status.HTTP_200_OK)

            # Initialize retry tracking
            retry_results = {
                "campaigns_attempted": 0,
                "campaigns_successful": 0,
                "campaigns_failed": 0,
                "total_products_synced": 0,
                "campaigns_resolved": 0,
                "campaigns_still_problematic": 0
            }

            campaign_results = []
            recommendations = []

            # Import campaign product service for retries
            from tiktok.services.campaign_products import CampaignProductService
            campaign_service = CampaignProductService()

            logger.info(f"🔄 Starting retry for {len(timeout_campaigns)} timeout campaigns")

            for timeout_campaign in timeout_campaigns:
                campaign_id = timeout_campaign.campaign_id
                retry_results["campaigns_attempted"] += 1

                campaign_start_time = timezone.now()

                try:
                    # Determine retry strategy based on failure history
                    if force_small_pages or timeout_campaign.failure_count >= 2:
                        # Use very small page sizes for problematic campaigns
                        page_size = max(10, 25 - (timeout_campaign.failure_count * 3))
                        retry_strategy = f"small_pages_{page_size}"

                        logger.info(f"🔄 Retrying campaign {campaign_id} with small pages (size: {page_size})")
                        products = campaign_service._get_campaign_products_with_small_pages(
                            campaign_id,
                            initial_page_size=page_size
                        )
                    else:
                        # Use normal strategy for campaigns with few failures
                        retry_strategy = "normal"
                        logger.info(f"🔄 Retrying campaign {campaign_id} with normal strategy")
                        products = campaign_service.partner_api.get_campaign_products(campaign_id=campaign_id)

                    # Save products if any were retrieved
                    products_synced = 0
                    if products:
                        save_result = campaign_service.save_products_from_api(campaign_id, products)
                        products_synced = save_result.get('saved_count', 0) + save_result.get('updated_count', 0)

                        # Mark as successful
                        timeout_campaign.mark_successful(len(products))
                        retry_results["campaigns_successful"] += 1
                        retry_results["campaigns_resolved"] += 1
                        retry_results["total_products_synced"] += products_synced

                        logger.info(f"✅ Campaign {campaign_id} retry successful: {products_synced} products")
                    else:
                        # No products found - still count as successful if no error
                        timeout_campaign.mark_successful(0)
                        retry_results["campaigns_successful"] += 1
                        retry_results["campaigns_resolved"] += 1

                        logger.info(f"✅ Campaign {campaign_id} retry successful: 0 products (empty campaign)")

                    campaign_duration = (timezone.now() - campaign_start_time).total_seconds()

                    campaign_results.append({
                        "campaign_id": campaign_id,
                        "status": "SUCCESS",
                        "products_synced": products_synced,
                        "previous_failures": timeout_campaign.failure_count,
                        "retry_strategy": retry_strategy,
                        "duration_seconds": round(campaign_duration, 2),
                        "now_resolved": True
                    })

                except Exception as retry_error:
                    # Retry failed
                    error_str = str(retry_error)
                    retry_results["campaigns_failed"] += 1
                    retry_results["campaigns_still_problematic"] += 1

                    # Update timeout campaign with new failure
                    if "504" in error_str:
                        timeout_campaign.increment_failure(
                            error_message=error_str,
                            timeout_type='FIRST_PAGE' if 'page_token=' not in error_str else 'PAGINATION'
                        )

                    campaign_duration = (timezone.now() - campaign_start_time).total_seconds()

                    campaign_results.append({
                        "campaign_id": campaign_id,
                        "status": "TIMEOUT" if "504" in error_str else "ERROR",
                        "products_synced": 0,
                        "previous_failures": timeout_campaign.failure_count,
                        "retry_strategy": retry_strategy,
                        "error": error_str[:200],
                        "duration_seconds": round(campaign_duration, 2),
                        "now_resolved": False
                    })

                    logger.error(f"❌ Campaign {campaign_id} retry failed: {error_str}")

                    # Add recommendations for problematic campaigns
                    if timeout_campaign.failure_count >= 5:
                        recommendations.append(f"Campaign {campaign_id} should be investigated manually (5+ failures)")
                    elif timeout_campaign.failure_count >= 3:
                        recommendations.append(f"Campaign {campaign_id} may need blacklisting (3+ failures)")

            # Add general recommendations
            if retry_results["campaigns_failed"] > retry_results["campaigns_successful"]:
                recommendations.append("Consider investigating TikTok API performance or campaign sizes")

            if retry_results["campaigns_still_problematic"] >= 3:
                recommendations.append("Consider blacklisting campaigns with 5+ consecutive failures")

            end_time = timezone.now()
            total_duration = (end_time - start_time).total_seconds()

            success_rate = (retry_results["campaigns_successful"] / retry_results["campaigns_attempted"] * 100) if retry_results["campaigns_attempted"] > 0 else 0

            logger.info(f"🎉 Timeout campaigns retry completed: {retry_results['campaigns_successful']}/{retry_results['campaigns_attempted']} successful ({success_rate:.1f}%)")

            return Response({
                "success": True,
                "message": f"Retry completed: {retry_results['campaigns_successful']}/{retry_results['campaigns_attempted']} campaigns successful",
                "data": {
                    "retry_summary": retry_results,
                    "campaign_results": campaign_results,
                    "recommendations": recommendations,
                    "success_rate_percent": round(success_rate, 1),
                    "total_duration_seconds": round(total_duration, 2)
                }
            }, status=status.HTTP_200_OK)

        except ValueError as ve:
            logger.error(f"❌ Invalid parameter in timeout campaigns retry: {ve}")
            return Response({
                "success": False,
                "errors": [f"Invalid parameter: {str(ve)}"],
                "message": "Invalid request parameters"
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.error(f"❌ Error during timeout campaigns retry: {e}")
            return Response({
                "success": False,
                "errors": [str(e)],
                "message": "Failed to retry timeout campaigns"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UpdateCampaignProductCountsView(APIView):
    permission_classes = [AllowAny]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_update_campaign_product_counts",
        summary="🔢 Update Campaign Product Counts",
        parameters=[
            OpenApiParameter(
                name="campaign_ids",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Comma-separated list of specific campaign IDs to update. If not provided, updates all campaigns.",
                required=False
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="✅ Campaign product counts updated successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "campaigns_processed": 25,
                            "campaigns_updated": 18,
                            "errors": []
                        },
                        "message": "Successfully updated product counts for 18 out of 25 campaigns"
                    }
                }
            ),
            500: OpenApiResponse(description="Internal server error")
        }
    )
    def post(self, request):
        """Update product counts for campaigns"""
        return CampaignHandler().update_campaign_product_counts(request)


class CircuitBreakerStatusView(APIView):
    """Get the current circuit breaker status for monitoring."""
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_circuit_breaker_status",
        summary="📊 Get Circuit Breaker Status",
        responses={200: OpenApiResponse(description="Circuit breaker status retrieved")}
    )
    def get(self, request):
        """Get circuit breaker status"""
        return CampaignHandler().get_circuit_breaker_status(request)


class CircuitBreakerResetView(APIView):
    """Manually reset the circuit breaker to CLOSED state."""
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_circuit_breaker_reset",
        summary="🔄 Reset Circuit Breaker",
        responses={200: OpenApiResponse(description="Circuit breaker reset successfully")}
    )
    def post(self, request):
        """Reset circuit breaker"""
        return CampaignHandler().reset_circuit_breaker(request)


class CleanupNonApprovedProductsView(APIView):
    """Clean up campaign products that are not APPROVED"""
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_cleanup_non_approved_products",
        summary="🧹 Clean Up Non-APPROVED Products",
        parameters=[
            OpenApiParameter(
                name="dry_run",
                type=str,
                location=OpenApiParameter.QUERY,
                description="If 'true', shows what would be deleted without deleting (default: true)",
                examples=[
                    OpenApiExample("Dry Run", value="true"),
                    OpenApiExample("Actual Delete", value="false")
                ]
            )
        ],
        responses={
            200: OpenApiResponse(
                description="Non-APPROVED products cleanup completed successfully",
                examples=[
                    OpenApiExample(
                        "Cleanup Results",
                        value={
                            "success": True,
                            "message": "Cleanup completed: 1247 non-APPROVED products deleted",
                            "data": {
                                "total_products": 5432,
                                "approved_products": 4185,
                                "non_approved_products": 1247,
                                "products_deleted": 1247,
                                "status_breakdown": [
                                    {"status": "PENDING", "count": 856},
                                    {"status": "REJECTED", "count": 234},
                                    {"status": "PENDING_CLOSED", "count": 157}
                                ],
                                "dry_run": False,
                                "processing_time": "2.34s"
                            }
                        }
                    )
                ]
            )
        }
    )
    def delete(self, request):
        handler = CampaignHandler()
        return handler.cleanup_non_approved_products(request)


class BulkCommissionRateRequestSerializer(serializers.Serializer):
    """Serializer for bulk commission rate calculation request"""

    product_ids = serializers.ListField(
        child=serializers.CharField(max_length=100),
        min_length=1,
        max_length=10000,
        help_text="List of product IDs to get calculated commission rates for (max 10,000)"
    )


class ProductCommissionRateSerializer(serializers.Serializer):
    """Serializer for individual product commission rate data"""

    product_id = serializers.CharField(help_text="Product ID")
    campaign_id = serializers.CharField(help_text="Campaign ID")
    name = serializers.CharField(help_text="Product name")
    shop_name = serializers.CharField(help_text="Shop name")

    # Commission rates (as percentages for display)
    calculated_commission_rate = serializers.FloatField(
        required=False, help_text="Calculated commission rate (%)"
    )
    partner_commission_rate = serializers.FloatField(
        required=False, help_text="Partner commission rate (%)"
    )
    open_collaboration_commission_rate = serializers.FloatField(
        required=False, help_text="Open collaboration commission rate (%)"
    )

    # Affiliate link information
    affiliate_link = serializers.CharField(
        required=False,
        help_text="Affiliate link URL (empty string if no link available)"
    )


class ProductCommissionRateSerializer(serializers.Serializer):
    """Serializer for individual product commission rate data"""

    product_id = serializers.CharField(help_text="Product ID")
    campaign_id = serializers.CharField(help_text="Campaign ID")
    name = serializers.CharField(help_text="Product name")
    shop_name = serializers.CharField(help_text="Shop name")

    # Commission rates (as percentages for display)
    calculated_commission_rate = serializers.FloatField(
        required=False, help_text="Calculated commission rate (%)"
    )
    partner_commission_rate = serializers.FloatField(
        required=False, help_text="Partner commission rate (%)"
    )
    open_collaboration_commission_rate = serializers.FloatField(
        required=False, help_text="Open collaboration commission rate (%)"
    )


class BulkCommissionRateResponseSerializer(serializers.Serializer):
    """Serializer for bulk commission rate calculation response"""

    total_products_requested = serializers.IntegerField(help_text="Number of products requested")
    products_found = serializers.IntegerField(help_text="Number of products found in database")
    processing_time_seconds = serializers.FloatField(help_text="Processing time in seconds")

    # Product commission rate data
    products = ProductCommissionRateSerializer(
        many=True,
        help_text="Product commission rate data"
    )


class BulkCommissionRateCalculationView(APIView):
    """
    API endpoint to get calculated commission rates for multiple products.

    This endpoint can handle up to 10,000 product IDs in a single request and returns
    the calculated commission rates from the campaign products table.
    """

    permission_classes = [AllowAny]

    @extend_schema(
        request=BulkCommissionRateRequestSerializer,
        responses={
            200: OpenApiResponse(
                response=BulkCommissionRateResponseSerializer,
                description="Commission rates retrieved successfully"
            ),
            400: OpenApiResponse(description="Invalid request parameters"),
            500: OpenApiResponse(description="Internal server error")
        },
        examples=[
            OpenApiExample(
                "Basic Request",
                summary="Get commission rates for multiple products",
                description="Get calculated commission rates and affiliate links for specific product IDs",
                value={
                    "product_ids": [
                        "1729760127115301867",
                        "1730789869073567924",
                        "1731000189341242238"
                    ]
                }
            ),
            OpenApiExample(
                "Large Batch Request",
                summary="Process large number of products",
                description="Example of processing many products efficiently",
                value={
                    "product_ids": ["1729760127115301867"] * 100  # Simulating 100 products
                }
            ),
            OpenApiExample(
                "Response Example",
                summary="Expected response format",
                description="Example response showing commission rates and affiliate links",
                value={
                    "success": True,
                    "message": "Commission rates retrieved for 2 products",
                    "data": {
                        "total_products_requested": 3,
                        "products_found": 2,
                        "processing_time_seconds": 0.045,
                        "products": [
                            {
                                "product_id": "1729760127115301867",
                                "campaign_id": "7482844496323594030",
                                "name": "Meoky 40oz Tumbler",
                                "shop_name": "Lucky Meoky",
                                "calculated_commission_rate": 16.0,
                                "partner_commission_rate": 17.0,
                                "open_collaboration_commission_rate": 10.0,
                                "affiliate_link": "https://affiliate-us.tiktok.com/api/v1/share/AJDpwg0qY8yP"
                            },
                            {
                                "product_id": "1730789869073567924",
                                "campaign_id": "7525367010570782478",
                                "name": "Fashion Item Without Affiliate Link",
                                "shop_name": "Fashion Shop",
                                "calculated_commission_rate": 18.5,
                                "partner_commission_rate": 20.0,
                                "open_collaboration_commission_rate": 15.0,
                                "affiliate_link": ""
                            }
                        ]
                    }
                }
            )
        ]
    )
    def post(self, request):
        """
        Get calculated commission rates for multiple products.

        Supports up to 10,000 product IDs per request with efficient database queries.
        """
        import time
        from tiktok.tables.campaign_products import CampaignProduct
        from tiktok.tables.affiliate_links import AffiliateLink

        start_time = time.time()

        try:
            # Validate request data
            serializer = BulkCommissionRateRequestSerializer(data=request.data)
            if not serializer.is_valid():
                return Response({
                    "success": False,
                    "message": "Invalid request parameters",
                    "errors": serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)

            product_ids = serializer.validated_data['product_ids']

            logger.info(f"🔢 Getting commission rates for {len(product_ids)} products")

            # Remove duplicates while preserving order
            unique_product_ids = list(dict.fromkeys(product_ids))
            if len(unique_product_ids) != len(product_ids):
                logger.info(f"📝 Removed {len(product_ids) - len(unique_product_ids)} duplicate product IDs")

            # Get campaign products by product IDs
            products = CampaignProduct.objects.filter(
                product_id__in=unique_product_ids,
                review_status='APPROVED'  # Only approved products
            )

            # Get affiliate links for these products
            affiliate_links = AffiliateLink.objects.filter(
                product_id__in=unique_product_ids,
                link_status='ACTIVE'  # Only active links
            )

            # Create a dictionary for quick affiliate link lookup by product_id
            affiliate_links_dict = {}
            for link in affiliate_links:
                if link.product_id not in affiliate_links_dict:
                    affiliate_links_dict[link.product_id] = []
                affiliate_links_dict[link.product_id].append({
                    "creator": link.creator,
                    "discord_id": link.discord_id,
                    "affiliate_link": link.affiliate_link,
                    "used_commission_rate": round(link.used_commission_rate / 100, 2) if link.used_commission_rate else None,
                    "link_id": link.link_id,
                    "generated_at": link.generated_at.isoformat() if link.generated_at else None,
                    "usage_count": link.usage_count
                })

            # Build product commission rate data
            product_data = []
            products_found = 0

            for product in products:
                products_found += 1

                # Build product data
                data = {
                    "product_id": product.product_id,
                    "campaign_id": product.campaign_id,
                    "name": product.name,
                    "shop_name": product.shop_name
                }

                # Add commission rates as percentages (convert from integer format)
                if product.calculated_commission_rate:
                    data["calculated_commission_rate"] = round(product.calculated_commission_rate / 100, 2)

                if product.partner_commission_rate:
                    data["partner_commission_rate"] = round(product.partner_commission_rate / 100, 2)

                if product.open_collaboration_commission_rate:
                    data["open_collaboration_commission_rate"] = round(product.open_collaboration_commission_rate / 100, 2)

                # Add affiliate link (first available link or empty string)
                if product.product_id in affiliate_links_dict:
                    product_affiliate_links = affiliate_links_dict[product.product_id]
                    if product_affiliate_links:
                        data["affiliate_link"] = product_affiliate_links[0]["affiliate_link"]
                    else:
                        data["affiliate_link"] = ""
                else:
                    data["affiliate_link"] = ""

                product_data.append(data)

            processing_time = time.time() - start_time

            # Build response
            response_data = {
                "total_products_requested": len(product_ids),
                "products_found": products_found,
                "processing_time_seconds": round(processing_time, 3),
                "products": product_data
            }

            logger.info(f"✅ Commission rate retrieval completed in {processing_time:.3f}s")
            logger.info(f"📊 Found {products_found} products out of {len(unique_product_ids)} requested")

            return Response({
                "success": True,
                "message": f"Commission rates retrieved for {products_found} products",
                "data": response_data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"❌ Error in bulk commission rate retrieval: {str(e)}")
            logger.error(f"🔍 Processing time before error: {processing_time:.3f}s")

            return Response({
                "success": False,
                "message": "Failed to retrieve commission rates",
                "errors": {"error": str(e)},
                "processing_time_seconds": round(processing_time, 3)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DeleteCampaignProductsView(APIView):
    """
    Delete all products for a specific campaign from the campaign products table.
    """

    @extend_schema(
        operation_id="delete_campaign_products",
        summary="Delete Campaign Products",
        parameters=[
            OpenApiParameter(
                name="campaign_id",
                type=str,
                location=OpenApiParameter.QUERY,
                required=True,
                description="Campaign ID to delete products for",
                examples=[
                    OpenApiExample(
                        "Example Campaign ID",
                        value="7571436314080610062"
                    )
                ]
            )
        ],
        responses={
            200: OpenApiResponse(
                description="Campaign products deleted successfully",
                examples=[
                    OpenApiExample(
                        "Successful Deletion",
                        value={
                            "success": True,
                            "message": "Successfully deleted 1500 products and related records for campaign 7571436314080610062",
                            "data": {
                                "campaign_id": "7571436314080610062",
                                "products_deleted": 1500,
                                "affiliate_links_deleted": 25,
                                "sample_matches_deleted": 8,
                                "campaign_updated": True,
                                "processing_time_seconds": 2.456,
                                "deletion_summary": {
                                    "total_records_deleted": 1533,
                                    "tables_affected": [
                                        "tiktok_campaign_products",
                                        "tiktok_affiliate_links",
                                        "tiktok_sample_product_matches",
                                        "tiktok_campaigns (product_count updated)"
                                    ]
                                }
                            }
                        }
                    ),
                    OpenApiExample(
                        "No Products Found",
                        value={
                            "success": True,
                            "message": "Campaign 7571436314080610062 has no products to delete",
                            "data": {
                                "campaign_id": "7571436314080610062",
                                "products_deleted": 0,
                                "affiliate_links_deleted": 0,
                                "sample_matches_deleted": 0,
                                "processing_time_seconds": 0.012,
                                "message": "No products found for this campaign"
                            }
                        }
                    )
                ]
            ),
            400: OpenApiResponse(
                description="Bad request - missing campaign_id",
                examples=[
                    OpenApiExample(
                        "Missing Campaign ID",
                        value={
                            "success": False,
                            "message": "Please provide a campaign_id parameter",
                            "errors": {"campaign_id": "Campaign ID is required"}
                        }
                    )
                ]
            ),
            500: OpenApiResponse(
                description="Internal server error",
                examples=[
                    OpenApiExample(
                        "Server Error",
                        value={
                            "success": False,
                            "message": "Failed to delete campaign products for campaign 7571436314080610062",
                            "errors": {"error": "Database connection error"}
                        }
                    )
                ]
            )
        },
        tags=["TikTok Partner Campaigns"]
    )
    def delete(self, request):
        """
        Delete all products for a specific campaign.

        This endpoint will:
        - Delete all campaign products for the specified campaign
        - Delete related affiliate links and sample product matches
        - Update the campaign's product count to 0
        - Return detailed deletion statistics

        **Important**: This operation cannot be undone. Use with caution.
        """
        handler = CampaignHandler()
        return handler.delete_campaign_products(request)


class SyncCampaignsDailyView(APIView):
    """
    Trigger daily incremental campaign sync.

    This endpoint compares today's campaigns from TikTok API with existing campaigns:
    - Deletes campaigns that are no longer available (and their products)
    - Adds new campaigns and fetches their products
    - Updates existing campaigns with fresh data

    This is more efficient than the full sync as it only processes changes.
    """
    permission_classes = [AllowAny]

    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_sync_campaigns_daily",
        summary="🔄 Sync Campaigns Daily (Incremental)",
        description="""
        **Daily Incremental Campaign Sync**

        This endpoint performs an intelligent diff-based sync:

        1. **Fetches today's campaigns** from TikTok API (all 4 sources)
        2. **Compares** with existing campaigns in database
        3. **Removes** campaigns no longer available (and their products)
        4. **Adds** new campaigns and fetches their products
        5. **Updates** existing campaigns with fresh data

        **Benefits over full sync:**
        - More efficient - only processes changes
        - Preserves existing product data for unchanged campaigns
        - Provides detailed change tracking

        **Scheduled:** Runs automatically daily at GMT+0 02:30 AM (prod) / 05:30 AM (dev)
        """,
        responses={
            200: OpenApiResponse(
                description="✅ Daily sync completed successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "status": "completed",
                            "campaigns_added": 5,
                            "campaigns_removed": 2,
                            "campaigns_updated": 43,
                            "products_added": 1250,
                            "products_removed": 500,
                            "new_campaign_ids": ["123", "456", "789"],
                            "removed_campaign_ids": ["111", "222"],
                            "total_campaigns_in_db": 50,
                            "total_products_in_db": 15000
                        },
                        "message": "Daily incremental campaign sync completed"
                    }
                }
            ),
            500: OpenApiResponse(
                description="❌ Internal server error during sync",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {"error": "TikTok API connection failed"},
                        "message": "Daily campaign sync failed"
                    }
                }
            ),
        },
    )
    def post(self, request):
        """
        🔄 Sync Campaigns Daily (Incremental)

        Performs intelligent diff-based sync comparing today's campaigns with existing data.
        """
        return CampaignHandler().sync_campaigns_daily(request)
