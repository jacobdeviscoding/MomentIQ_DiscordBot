from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from tiktok.handlers.campaigns import CampaignHandler
from core.constants import TIKTOK_CAMPAIGNS
from tiktok.serializers.campaigns import (
    CampaignSearchSerializer,
    CampaignResponseSerializer
)


class GetCampaignsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_get_campaigns",
        summary="Get Campaigns",
        description="Retrieve campaigns for TikTok affiliate partner with campaign IDs",
        request=CampaignSearchSerializer,
        responses={
            200: OpenApiResponse(
                description="Campaigns retrieved successfully",
                response=CampaignResponseSerializer
            ),
            400: OpenApiResponse(description="Invalid data"),
            500: OpenApiResponse(description="Internal server error"),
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
            500: OpenApiResponse(description="Internal server error"),
        },
    )
    def get(self, request):
        return CampaignHandler().get_campaign_products(request)


class SyncAllCampaignProductsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CAMPAIGNS],
        operation_id="tt_partner_sync_all_campaign_products",
        summary="🔄 Sync All Campaign Products",
        description="""
        **Automatically fetch and store products for ALL campaigns in the database.**

        ## What this API does:
        1. 📋 Gets all campaign IDs from the Campaign table in database
        2. 🔄 Calls TikTok Partner API for each campaign to get its products
        3. 💾 Saves/updates all products in the CampaignProduct table
        4. 📊 Returns comprehensive statistics about the sync process

        ## Use Cases:
        - **Daily Sync**: Run this daily to keep product data up-to-date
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
                description="❌ Internal server error",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {
                            "error": "Partner authentication error: access token is missing"
                        }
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
