from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import JSONParser, FormParser, MultiPartParser
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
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
    review_status = serializers.CharField(help_text="Review status (PENDING, APPROVED, REJECTED)")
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
    calculated_commission_rate = serializers.FloatField(required=False, help_text="Calculated commission rate with 0.75 multiplier (%)")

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
        description="""Retrieve campaigns for TikTok affiliate partner with campaign IDs.

        **Validation Rules:**
        - For `campaign_type="EXCLUSIVE_TIKTOK_SHOP"`:
          - `query_type_filter` must be "AVAILABLE" or "JOINED"
          - `status` must be "UNSPECIFIED"
        - For `campaign_type="SELLER_CAMPAIGNS"`:
          - `query_type_filter` must be "MARKETPLACE" or "JOINED"
          - `status` can be "READY", "UPCOMING", "ONGOING", or "CLOSED"
        - For `campaign_type="GS_SELLING_CAMPAIGNS"`:
          - `query_type_filter` must be "DEFAULT"
          - `status` can be "READY", "UPCOMING", "ONGOING", or "CLOSED"
        - For other campaign types:
          - `query_type_filter` can be "DEFAULT"
          - `status` can be "READY", "UPCOMING", "ONGOING", or "CLOSED"
        """,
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
        description="Retrieve products for a specific TikTok affiliate partner campaign",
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
                name="review_status",
                description="Filter by review status (PENDING, APPROVED, REJECTED)",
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
        description="""Sync all campaigns from TikTok API by clearing existing data and fetching fresh campaigns.

        **What this endpoint does:**
        1. 🗑️ **Deletes all existing campaigns** from the database
        2. 🔄 **Resets auto-increment sequence** (optional - starts IDs from 1)
        3. 📥 **Fetches campaigns from multiple sources:**
           - EXCLUSIVE_TIKTOK_SHOP campaigns (JOINED, UNSPECIFIED)
           - MY_CAMPAIGNS (DEFAULT, ONGOING)
           - SELLER_CAMPAIGNS (JOINED, ONGOING)
           - GS_SELLING_CAMPAIGNS (DEFAULT, ONGOING)
        4. 💾 **Saves all new campaigns** to the database

        **Query Parameters:**
        - **reset_sequence** (optional): Set to 'false' to preserve auto-increment sequence
          - Default: 'true' (new campaigns start from ID 1)
          - If 'false': New campaigns continue from last ID

        **Use this endpoint to:**
        - Refresh your entire campaigns catalog with clean IDs
        - Get the latest campaign data from TikTok
        - Clean up old/stale campaign records
        - Ensure your database matches TikTok's current campaigns

        **Example Usage:**
        ```bash
        # Sync with sequence reset (default - campaigns start from ID 1)
        POST /v1/tiktok/partner/campaigns/sync-all/

        # Sync without sequence reset (preserve existing ID sequence)
        POST /v1/tiktok/partner/campaigns/sync-all/?reset_sequence=false
        ```

        **⚠️ Important:** This will remove ALL existing campaigns and replace them with fresh data from TikTok API.
        """,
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
        description="""
        **Automatically fetch and store products for ALL campaigns in the database with enhanced error handling.**

        ## What this API does:
        1. 📋 Gets all campaign IDs from the Campaign table in database
        2. 🔄 Calls TikTok Partner API for each campaign to get its products (with enhanced retry mechanism)
        3. 💾 Saves/updates all products in the CampaignProduct table
        4. 📊 Returns comprehensive statistics about the sync process

        ## 🛡️ Enhanced Error Handling (NEW):
        - **504 Gateway Timeout**: Automatically retried up to 5 times with exponential backoff
        - **502/503 Server Errors**: Smart retry with increasing delays (2s→4s→8s→16s)
        - **Circuit Breaker**: Protects against API overload, preserves existing data during outages
        - **Data Protection**: Backup-and-restore mechanism prevents data loss during API failures

        ## Use Cases:
        - **Daily Sync**: Run this daily to keep product data up-to-date (now more reliable!)
        - **Initial Setup**: First-time sync to populate product database
        - **Manual Refresh**: Trigger when you need fresh product data

        ## Expected Process:
        - If you have 53 campaigns in database, this will make 53 API calls
        - Each campaign may have 1-100+ products
        - All products will be saved with complete details (pricing, inventory, commissions, etc.)
        - Duplicate products are automatically handled (update existing)

        ## Response includes:
        - Total campaigns processed
        - Success/failure counts
        - Number of products saved/updated
        - Detailed error messages if any
        - Overall success rate percentage

        ## Automation Options:

        ### 🔄 Manual Trigger (This API)
        - Use this Swagger endpoint for immediate sync
        - Perfect for testing or one-time updates
        - Returns detailed results immediately

        ### ⏰ Automated Scheduling (Recommended)
        **Django Management Command:**
        ```bash
        # Daily sync at 2 AM via cron
        0 2 * * * python manage.py sync_campaign_products

        # Test run (dry run)
        python manage.py sync_campaign_products --dry-run --verbose
        ```

        **Docker/Kubernetes:**
        - Set up CronJob for daily execution
        - Run during off-peak hours (2-4 AM)
        - Monitor logs and success rates

        ### 📅 Recommended Schedule:
        - **Daily**: Best for most use cases (fresh data, manageable load)
        - **Twice daily**: For high-frequency product updates
        - **Weekly**: For stable catalogs with infrequent changes
        - **After campaign sync**: Always run after syncing campaigns

        ⚠️ **Performance Notes**:
        - Takes 2-10 minutes for 50+ campaigns
        - TikTok API rate limits may apply
        - Consider running during off-peak hours
        """,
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
        description="""
        **⚠️ DESTRUCTIVE OPERATION: Remove all campaign products from the database.**

        ## ⚠️ WARNING - READ CAREFULLY:
        This endpoint will **PERMANENTLY DELETE ALL CAMPAIGN PRODUCTS** from the database.
        This action **CANNOT BE UNDONE** without restoring from a backup.

        ## What this API does:
        1. 🗑️ Deletes ALL records from the campaign_products table
        2. 🔄 Optionally resets auto-increment sequence to start from ID 1
        3. 📊 Returns count of deleted products
        4. ✅ Uses database transaction for safety
        5. 📝 Logs the destructive operation for audit trail

        ## Query Parameters:
        - **reset_sequence** (optional): Set to 'true' to reset auto-increment sequence
          - If 'true': Next inserted product will have ID = 1
          - If 'false' (default): Next inserted product continues from last ID

        ## Use Cases:
        - **Data Reset**: Clear all products before a fresh sync
        - **Cleanup**: Remove all products when changing data structure
        - **Testing**: Clear test data in development environments
        - **Migration**: Prepare for data migration or schema changes

        ## Safety Features:
        - ✅ Transaction-based deletion (atomic operation)
        - ✅ Pre-deletion count verification
        - ✅ Post-deletion count verification
        - ✅ Optional sequence reset for clean restart
        - ✅ Detailed logging for audit trail
        - ✅ Returns detailed deletion statistics

        ## Response includes:
        - Number of products deleted
        - Before/after counts for verification
        - Deletion details and operation status
        - Table status (cleared/already_empty)
        - Sequence reset status and success

        ## ⚠️ IMPORTANT NOTES:
        - **Backup First**: Always backup your database before using this endpoint
        - **Production Warning**: Use extreme caution in production environments
        - **No Undo**: This operation cannot be reversed
        - **Audit Trail**: All deletions are logged for compliance

        ## Example Usage:
        ```bash
        # Clear all products (keep sequence)
        DELETE /v1/tiktok/partner/campaigns/products/clear-all/

        # Clear all products and reset sequence to start from ID 1
        DELETE /v1/tiktok/partner/campaigns/products/clear-all/?reset_sequence=true
        ```

        ## Example Response:
        ```json
        {
          "success": true,
          "data": {
            "products_deleted": 1247,
            "products_before": 1247,
            "products_after": 0,
            "table_status": "cleared",
            "operation": "clear_all_campaign_products",
            "sequence_reset": true,
            "sequence_reset_requested": true
          },
          "message": "Successfully cleared all campaign products. Deleted 1247 products from the database."
        }
        ```
        """,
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


class ClearAllCampaignProductsSafeView(APIView):
    """
    Safely clear all campaign products from the database using batch deletion.

    This is a safer alternative to the regular clear-all API that processes
    deletions in batches to avoid overwhelming the server.
    """
    permission_classes = [AllowAny]

    # Add empty serializer to fix drf-spectacular warning
    class EmptySerializer(serializers.Serializer):
        pass
    serializer_class = EmptySerializer

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_clear_all_campaign_products_safe",
        summary="🛡️ Safely Clear All Campaign Products (Batch Processing)",
        description="""
        **🛡️ SAFE BATCH DELETION: Remove all campaign products using batch processing.**

        ## 🛡️ Why Use This Safe Version:
        - **Prevents server crashes** by processing deletions in small batches
        - **Lower CPU usage** compared to bulk deletion
        - **Progress tracking** with real-time status updates
        - **Interruptible** - can be stopped if needed
        - **Memory efficient** - doesn't load all records at once

        ## How It Works:
        1. 📊 Counts total products to delete
        2. 🔄 Deletes products in batches (default: 1000 per batch)
        3. 📈 Reports progress after each batch
        4. 🛡️ Uses small delays between batches to prevent server overload
        5. ✅ Optionally resets sequence after all batches complete

        ## Query Parameters:
        - **batch_size** (optional): Number of products to delete per batch (default: 1000, max: 5000)
        - **delay_ms** (optional): Milliseconds to wait between batches (default: 100)
        - **reset_sequence** (optional): Set to 'true' to reset auto-increment sequence

        ## Use Cases:
        - **Large datasets** (>100K products) that crash the regular API
        - **Production environments** where server stability is critical
        - **Gradual cleanup** without impacting other operations
        - **Monitored deletion** with progress tracking

        ## Example Usage:
        ```bash
        # Safe deletion with default settings
        DELETE /v1/tiktok/partner/campaigns/products/clear-all-safe/

        # Custom batch size and delay
        DELETE /v1/tiktok/partner/campaigns/products/clear-all-safe/?batch_size=500&delay_ms=200

        # Safe deletion with sequence reset
        DELETE /v1/tiktok/partner/campaigns/products/clear-all-safe/?reset_sequence=true
        ```

        **⚠️ Note:** This method is slower but much safer for large datasets.
        """,
        parameters=[
            OpenApiParameter(
                name="batch_size",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Number of products to delete per batch (default: 1000, max: 5000)",
                required=False
            ),
            OpenApiParameter(
                name="delay_ms",
                type=int,
                location=OpenApiParameter.QUERY,
                description="Milliseconds to wait between batches (default: 100)",
                required=False
            ),
            OpenApiParameter(
                name="reset_sequence",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Set to 'true' to reset auto-increment sequence",
                required=False,
                enum=["true", "false"]
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="✅ All campaign products cleared safely",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "products_deleted": 125000,
                            "products_before": 125000,
                            "products_after": 0,
                            "batches_processed": 125,
                            "batch_size": 1000,
                            "total_duration_seconds": 45.2,
                            "average_batch_time_ms": 361,
                            "deletion_method": "BATCH_DELETE",
                            "sequence_reset": True,
                            "performance_stats": {
                                "fastest_batch_ms": 280,
                                "slowest_batch_ms": 450,
                                "total_delay_time_ms": 12500
                            }
                        },
                        "message": "Successfully cleared 125,000 campaign products in 125 batches"
                    }
                }
            ),
            400: OpenApiResponse(
                description="❌ Invalid parameters",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": ["batch_size must be between 100 and 5000"],
                        "message": "Invalid request parameters"
                    }
                }
            )
        }
    )
    def delete(self, request):
        """
        🛡️ Safely Clear All Campaign Products using batch processing.

        This method processes deletions in batches to prevent server crashes.
        """
        return CampaignHandler().clear_all_campaign_products_safe(request)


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
        description="""
        **Match new sample applications with campaign products based on product IDs.**

        ## What this API does:
        1. 📋 Gets new sample applications from the database
        2. 🔍 Searches campaign products for matching product IDs (sample_product_id = product_id)
        3. 💾 Creates SampleProductMatch records with creator info, commission rates, and product details
        4. 📊 Returns comprehensive matching statistics

        ## Matching Process:
        - For each sample application, searches campaign products by product ID
        - If match found, creates/updates SampleProductMatch record with:
          - Creator information (username, Discord ID)
          - Sample application data (commission rates, sample product ID)
          - Campaign product data (pricing, inventory, category, etc.)
          - Match metadata (status, date, references)

        ## Use Cases:
        - **Daily Processing**: Run after getting new sample applications
        - **Batch Matching**: Process multiple sample applications at once
        - **Creator Tracking**: Track which creators requested which products
        - **Commission Analysis**: Compare sample vs campaign commission rates

        ## Query Parameters:
        - `limit` (optional): Limit number of sample applications to process (for testing)

        ## Response includes:
        - Total sample applications processed
        - Number of matches found/created/updated
        - Applications with no matches
        - Overall statistics about all matches in database
        - Detailed error messages if any

        ## Expected Workflow:
        1. **Get sample applications** (daily sync)
        2. **Sync campaign products** (daily sync)
        3. **Run this matching API** (after both syncs complete)
        4. **Use matched data** for creator notifications, commission tracking, etc.

        ⚠️ **Note**: Requires both sample applications and campaign products to be synced first.
        """,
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
        description="""
        **Start asynchronous sync of campaign products to avoid timeout issues.**

        ## What this API does:
        1. 🚀 Starts a background Celery task to sync all campaign products
        2. ⚡ Returns immediately with a task ID (no waiting for completion)
        3. 📋 Use the task ID to check status and get results later

        ## Why use this instead of the regular sync?
        - **No timeout issues**: Nginx 10-minute timeout won't affect this
        - **Background processing**: Task runs in Celery worker, not web server
        - **Better monitoring**: Can check progress and get detailed results
        - **Scalable**: Multiple sync tasks can run simultaneously

        ## How to use:
        1. **Start sync**: Call this endpoint to get a task ID
        2. **Check status**: Use the task ID with the status endpoint
        3. **Get results**: Task result includes all sync statistics

        ## Response includes:
        - Task ID for status checking
        - Confirmation that task started
        - Instructions for checking status

        ## Next steps:
        Use the task ID with `GET /v1/tiktok/partner/campaigns/task-status/?task_id=<task_id>`
        to check progress and get final results.
        """,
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
        description="""
        **Check the status and results of a background task.**

        ## What this API does:
        1. 📋 Takes a task ID from the async sync endpoint
        2. 🔍 Checks the current status of the background task
        3. 📊 Returns results when task is complete

        ## Task Status Values:
        - **PENDING**: Task is waiting to start
        - **STARTED**: Task is currently running
        - **SUCCESS**: Task completed successfully
        - **FAILURE**: Task failed with an error
        - **RETRY**: Task is being retried

        ## Response includes:
        - Current task status
        - Whether task is ready (completed)
        - Full results when task is successful
        - Error details if task failed

        ## Usage:
        Poll this endpoint every 30-60 seconds until `ready: true`
        """,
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
        description="""Get campaigns that have been blacklisted due to consistent first-page failures.

        This endpoint returns:
        - List of blacklisted campaigns with failure counts
        - Total number of blacklisted campaigns
        - Number of campaigns that will be skipped (failure count >= 3)

        Campaigns are automatically blacklisted after 3 consecutive first-page 504 timeout failures
        to improve overall sync performance by avoiding campaigns that consistently fail.
        """,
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
        description="""
        Generate a TikTok affiliate partner campaign product promotion link.

        **Use Cases:**
        - Test affiliate link generation with specific commission rates
        - Generate links manually for testing
        - Test API integration with TikTok Partner API

        **Commission Rate Format:**
        - Use integers (e.g., 1000 = 10.00%, 2200 = 22.00%, 2500 = 25.00%)
        - Higher rates provide better creator earnings

        **Requirements:**
        - Valid campaign_id and product_id from TikTok
        - Partner authentication must be configured
        - Creator matchmaking cipher must be available

        **Example Request:**
        ```json
        {
          "campaign_id": "7373988288167036678",
          "product_id": "1730064726487763199",
          "creator_commission_rate": 2500
        }
        ```
        """,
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
        description="""Get all campaign products stored in the database.

        This endpoint returns all products from the campaign_products table with optional filtering.
        Products include pricing, commission rates, inventory, and complete product details.

        **Features:**
        - Pagination support (limit/offset)
        - Filtering by campaign_id, shop_name, review_status, category_id
        - Search by product name
        - Commission rates displayed as percentages
        - Formatted pricing information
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
                name="review_status",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter by review status (PENDING, APPROVED, REJECTED)",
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
                examples={
                    "application/json": {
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
                                    "main_image_url": "https://example.com/image.jpg",
                                    "category_name": "Electronics",
                                    "review_status": "APPROVED",
                                    "is_available": True,
                                    "lowest_price_formatted": "USD 25.99",
                                    "inventory": 100,
                                    "total_commission_rate": 22.0,
                                    "calculated_commission_rate": 19.0,
                                    "created_at": "2024-11-05T10:30:00Z"
                                }
                            ],
                            "pagination": {
                                "total": 150,
                                "limit": 50,
                                "offset": 0,
                                "has_next": True,
                                "has_previous": False
                            }
                        },
                        "response_time": "0.15s"
                    }
                }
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
            review_status = request.GET.get('review_status')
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

            if review_status:
                if review_status.upper() not in ['PENDING', 'APPROVED', 'REJECTED']:
                    return Response({
                        "success": False,
                        "errors": ["Invalid review_status. Must be PENDING, APPROVED, or REJECTED."],
                        "message": "Invalid request parameters"
                    }, status=status.HTTP_400_BAD_REQUEST)
                queryset = queryset.filter(review_status=review_status.upper())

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
        description="""
        Clean up duplicate campaign products in the database.

        **Logic:**
        1. **Group by product_id** - Find products with the same product ID across different campaigns
        2. **Keep most recent** - Prioritize records with latest `last_synced_at` timestamp
        3. **Keep higher commission rates** - When commission rates differ, keep the higher calculated commission rate
        4. **Remove duplicates** - Delete lower commission rate and older duplicate records

        **Example:**
        ```
        Before cleanup:
        - Product 1729424049650962861 in Campaign A: 27% commission (Nov 6, 7:21 AM)
        - Product 1729424049650962861 in Campaign B: 19% commission (Nov 6, 7:15 AM)
        - Product 1729424049650962861 in Campaign C: 23% commission (Nov 3, 12:37 AM)

        After cleanup:
        - Product 1729424049650962861 in Campaign A: 27% commission (Nov 6, 7:21 AM) ✅ KEPT
        - Product 1729424049650962861 in Campaign B: 19% commission (Nov 6, 7:15 AM) ✅ KEPT
        - Product 1729424049650962861 in Campaign C: 23% commission (Nov 3, 12:37 AM) ❌ REMOVED
        ```

        **Safety:**
        - Dry run mode available with `?dry_run=true`
        - Detailed logging of all operations
        - Backup recommendations before cleanup
        """,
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
        description="""
        Clean up campaign products from CLOSED campaigns.

        CLOSED campaigns are no longer active, so their products should be removed
        to keep the database clean and avoid processing ended campaigns.

        ### 🎯 **What This Does:**
        1. **Identifies CLOSED campaigns** in the database
        2. **Finds all products** associated with those campaigns
        3. **Removes the products** (or shows what would be removed in dry-run mode)
        4. **Reports cleanup statistics**

        ### 📊 **Query Parameters:**
        - `dry_run` (bool): If true, only show what would be deleted without actually deleting (default: true)

        ### ✅ **Use Cases:**
        - **Database maintenance**: Remove outdated products from ended campaigns
        - **Performance optimization**: Reduce database size and query overhead
        - **Data hygiene**: Keep only active campaign products
        - **Testing**: Use dry_run=true to preview cleanup results

        ### 🔧 **Examples:**
        ```bash
        # Preview what would be cleaned up (safe)
        POST /v1/tiktok/partner/campaigns/products/cleanup-closed/?dry_run=true

        # Actually perform the cleanup
        POST /v1/tiktok/partner/campaigns/products/cleanup-closed/?dry_run=false
        ```

        ### 📈 **Response Data:**
        - `closed_campaigns_found`: Number of CLOSED campaigns found
        - `products_deleted`: Number of products removed (or would be removed)
        - `dry_run`: Whether this was a dry run
        - `processing_time`: Time taken for the operation
        - `closed_campaign_ids`: Sample of CLOSED campaign IDs (first 10)
        """,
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
        description="""
        Clean up CLOSED campaigns from the campaigns table.

        CLOSED campaigns are no longer active, so they can be removed
        to keep the database clean and reduce storage overhead.

        ### 🎯 **What This Does:**
        1. **Identifies CLOSED campaigns** in the campaigns table
        2. **Removes the campaign records** (or shows what would be removed in dry-run mode)
        3. **Reports cleanup statistics**

        ### ⚠️ **Important Notes:**
        - This removes the campaign records themselves from the campaigns table
        - Consider running the CLOSED campaign products cleanup first to remove associated products
        - Use dry_run=true to preview what would be deleted before actual deletion

        ### 📊 **Query Parameters:**
        - `dry_run` (bool): If true, only show what would be deleted without actually deleting (default: true)

        ### ✅ **Use Cases:**
        - **Database maintenance**: Remove outdated campaign records
        - **Storage optimization**: Reduce database size by removing ended campaigns
        - **Data hygiene**: Keep only active campaigns in the system
        - **Testing**: Use dry_run=true to preview cleanup results

        ### 🔧 **Examples:**
        ```bash
        # Preview what campaigns would be cleaned up (safe)
        POST /v1/tiktok/partner/campaigns/cleanup-closed/?dry_run=true

        # Actually perform the cleanup
        POST /v1/tiktok/partner/campaigns/cleanup-closed/?dry_run=false
        ```

        ### 📈 **Response Data:**
        - `campaigns_deleted`: Number of campaigns removed (or would be removed)
        - `dry_run`: Whether this was a dry run
        - `processing_time`: Time taken for the operation
        - `sample_campaigns`: Sample of campaigns that were/would be deleted (first 5)

        ### 🔄 **Recommended Workflow:**
        1. First run CLOSED campaign products cleanup: `POST /campaigns/products/cleanup-closed/`
        2. Then run CLOSED campaigns cleanup: `POST /campaigns/cleanup-closed/`
        """,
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
        description="""
        Comprehensive cleanup of all CLOSED campaign data in a single operation.

        This endpoint performs both:
        1. **CLOSED campaign products cleanup** - Removes products from CLOSED campaigns
        2. **CLOSED campaigns cleanup** - Removes the CLOSED campaign records themselves

        ### 🎯 **What This Does:**
        1. **Step 1**: Identifies and removes all products from CLOSED campaigns
        2. **Step 2**: Identifies and removes all CLOSED campaign records
        3. **Reports comprehensive statistics** for both operations

        ### ✅ **Benefits:**
        - **One-click cleanup**: Handles both products and campaigns in single call
        - **Proper order**: Products are cleaned up first, then campaigns
        - **Comprehensive reporting**: Shows results for both operations
        - **Safe operation**: Dry-run support for testing

        ### 📊 **Query Parameters:**
        - `dry_run` (bool): If true, only show what would be deleted without actually deleting (default: true)

        ### 🔧 **Examples:**
        ```bash
        # Preview comprehensive cleanup (safe)
        POST /v1/tiktok/partner/campaigns/cleanup-all-closed/?dry_run=true

        # Perform comprehensive cleanup
        POST /v1/tiktok/partner/campaigns/cleanup-all-closed/?dry_run=false
        ```

        ### 📈 **Response Data:**
        - `products_cleanup`: Results from products cleanup operation
        - `campaigns_cleanup`: Results from campaigns cleanup operation
        - `summary`: Combined statistics and totals

        ### 🚀 **Recommended Usage:**
        Use this endpoint for regular maintenance to keep your database clean by removing
        all data associated with ended campaigns in a single operation.
        """,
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
        description="""
        **Fetch and store ALL products for a specific campaign with detailed debugging information.**

        ## What this API does:
        1. 📋 Takes a campaign ID as parameter
        2. 🔄 Calls TikTok Partner API to get ALL pages of products for that campaign
        3. 💾 Saves/updates all products in the CampaignProduct table
        4. 📊 Returns detailed statistics and product information

        ## 🛡️ Enhanced Features:
        - **Complete Pagination**: Gets ALL pages, not just the first page
        - **Detailed Logging**: Shows exactly what products were found and saved
        - **Error Handling**: Handles timeouts and API errors gracefully
        - **Progress Tracking**: Shows pagination progress and timing
        - **Debugging Info**: Returns product details for verification

        ## Use Cases:
        - **Debug Individual Campaigns**: Test specific campaigns that are failing
        - **Verify Pagination**: Ensure all pages of products are being fetched
        - **Product Analysis**: See exactly what products exist for a campaign
        - **Testing**: Test the sync logic on a single campaign before running bulk sync

        ## Expected Process:
        - API will fetch page 1, then page 2, then page 3, etc. until all products are retrieved
        - Each product will be saved with complete details (pricing, inventory, commissions, etc.)
        - Duplicate products are automatically handled (update existing)
        - Returns detailed breakdown of what was found and saved

        ## Response includes:
        - Campaign information
        - Total pages processed
        - Number of products found per page
        - Products saved vs updated counts
        - Detailed product information (first 10 products)
        - Processing time and pagination details
        - Any errors encountered

        ## Parameters:
        - **campaign_id**: Required - The TikTok campaign ID to sync products for
        - **include_products**: Optional - Include detailed product info in response (default: true)
        - **max_pages**: Optional - Limit number of pages to process (for testing, default: unlimited)
        """,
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
                                "processing_time_seconds": 45.2,
                                "pages_details": [
                                    {"page": 1, "products_count": 20, "processing_time": 3.1},
                                    {"page": 2, "products_count": 20, "processing_time": 2.8},
                                    "..."
                                ]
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
        description="""List campaigns that have experienced timeout errors during product sync.

        **What this endpoint returns:**
        1. 📋 **All timeout campaigns** with failure details
        2. 📊 **Statistics** about timeout patterns
        3. 🎯 **Filtering options** by status, failure count, timeout type
        4. 📈 **Sorting** by failure count, last timeout date

        **Query Parameters:**
        - **status** (optional): Filter by status (ACTIVE, RESOLVED, BLACKLISTED, INVESTIGATING)
        - **min_failures** (optional): Minimum failure count (default: 1)
        - **timeout_type** (optional): Filter by timeout type (FIRST_PAGE, PAGINATION, CONNECTION, READ_TIMEOUT)
        - **campaign_type** (optional): Filter by campaign type (e.g., EXCLUSIVE_TIKTOK_SHOP)
        - **limit** (optional): Number of results to return (default: 50, max: 500)
        - **offset** (optional): Pagination offset (default: 0)

        **Use this endpoint to:**
        - Identify campaigns that consistently timeout
        - Plan targeted retry strategies
        - Monitor timeout patterns and trends
        - Generate reports on problematic campaigns

        **Example Usage:**
        ```bash
        # Get all active timeout campaigns
        GET /v1/tiktok/partner/campaigns/timeout-campaigns/

        # Get campaigns with 3+ failures
        GET /v1/tiktok/partner/campaigns/timeout-campaigns/?min_failures=3

        # Get blacklisted campaigns
        GET /v1/tiktok/partner/campaigns/timeout-campaigns/?status=BLACKLISTED

        # Get EXCLUSIVE_TIKTOK_SHOP timeout campaigns
        GET /v1/tiktok/partner/campaigns/timeout-campaigns/?campaign_type=EXCLUSIVE_TIKTOK_SHOP
        ```
        """,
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
        description="""Retry syncing products for campaigns that have experienced timeout errors.

        **What this endpoint does:**
        1. 🎯 **Targets specific timeout campaigns** based on filters
        2. 🔧 **Uses optimized settings** (small page sizes, extended timeouts)
        3. 📊 **Tracks retry results** and updates timeout campaign status
        4. 🛡️ **Applies safety limits** to prevent overwhelming the API

        **Query Parameters:**
        - **status** (optional): Only retry campaigns with specific status (default: ACTIVE)
        - **max_failures** (optional): Only retry campaigns with failures <= this number (default: 10)
        - **campaign_ids** (optional): Comma-separated list of specific campaign IDs to retry
        - **limit** (optional): Maximum number of campaigns to retry (default: 10, max: 50)
        - **force_small_pages** (optional): Force use of small page sizes (default: true)

        **Safety Features:**
        - Limited to 50 campaigns per request
        - Uses small page sizes by default
        - Skips blacklisted campaigns unless explicitly requested
        - Tracks retry attempts to prevent infinite loops

        **Example Usage:**
        ```bash
        # Retry all active timeout campaigns (up to 10)
        POST /v1/tiktok/partner/campaigns/timeout-campaigns/retry/

        # Retry specific campaigns
        POST /v1/tiktok/partner/campaigns/timeout-campaigns/retry/?campaign_ids=7493478275915876139,7493419715589408555

        # Retry campaigns with low failure counts
        POST /v1/tiktok/partner/campaigns/timeout-campaigns/retry/?max_failures=3&limit=20
        ```

        **⚠️ Important:** This endpoint uses optimized retry strategies but may still experience timeouts for very large campaigns.
        """,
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
