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


class MatchSampleProductsView(APIView):
    permission_classes = [AllowAny]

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
                description="❌ Internal server error",
                examples={
                    "application/json": {
                        "success": False,
                        "errors": {
                            "error": "Database connection error"
                        }
                    }
                }
            ),
        },
    )
    def post(self, request):
        """
        🔍 Match Sample Applications with Campaign Products

        Finds matches between sample product IDs and campaign product IDs,
        creating SampleProductMatch records with creator and product details.
        """
        return CampaignHandler().match_sample_products(request)
