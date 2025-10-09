from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from tiktok.handlers.campaigns import CampaignHandler
from tiktok.services.affiliate_links import AffiliateLinkService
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


class GenerateAffiliateLinkView(APIView):
    """
    Generate TikTok affiliate partner campaign product promotion link.

    This endpoint allows you to generate affiliate links for specific products
    with custom commission rates for testing and manual link generation.
    """

    @swagger_auto_schema(
        operation_summary="🔗 Generate Affiliate Link",
        operation_description="""
        Generate a TikTok affiliate partner campaign product promotion link.

        **Use Cases:**
        - Test affiliate link generation with specific commission rates
        - Generate links manually for creators
        - Test API integration with TikTok Partner API

        **Commission Rate Format:**
        - Use integers (e.g., 1000 = 10.00%, 2200 = 22.00%)
        - Higher rates provide better creator earnings

        **Requirements:**
        - Valid campaign_id and product_id from TikTok
        - Partner authentication must be configured
        - Creator matchmaking cipher must be available
        """,
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['campaign_id', 'product_id', 'creator_commission_rate'],
            properties={
                'campaign_id': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description='TikTok campaign ID (e.g., "7373988288167036678")',
                    example="7373988288167036678"
                ),
                'product_id': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description='TikTok product ID (e.g., "1730064726487763199")',
                    example="1730064726487763199"
                ),
                'creator_commission_rate': openapi.Schema(
                    type=openapi.TYPE_INTEGER,
                    description='Commission rate as integer (1000 = 10.00%, 2200 = 22.00%)',
                    example=2200,
                    minimum=100,
                    maximum=5000
                ),
                'creator': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description='Creator username (optional, for tracking)',
                    example="john_creator"
                ),
                'discord_id': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description='Creator Discord ID (optional, for tracking)',
                    example="123456789012345678"
                ),
                'save_to_database': openapi.Schema(
                    type=openapi.TYPE_BOOLEAN,
                    description='Whether to save the generated link to database',
                    example=True,
                    default=False
                )
            }
        ),
        responses={
            200: openapi.Response(
                description="Affiliate link generated successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'success': openapi.Schema(type=openapi.TYPE_BOOLEAN, example=True),
                        'message': openapi.Schema(type=openapi.TYPE_STRING, example="Affiliate link generated successfully"),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'affiliate_link': openapi.Schema(
                                    type=openapi.TYPE_STRING,
                                    description='Generated affiliate promotion link',
                                    example="https://tiktok.com/affiliate/link/..."
                                ),
                                'link_id': openapi.Schema(
                                    type=openapi.TYPE_STRING,
                                    description='TikTok link ID',
                                    example="link_123456789"
                                ),
                                'campaign_id': openapi.Schema(type=openapi.TYPE_STRING, example="7373988288167036678"),
                                'product_id': openapi.Schema(type=openapi.TYPE_STRING, example="1730064726487763199"),
                                'creator_commission_rate': openapi.Schema(type=openapi.TYPE_INTEGER, example=2200),
                                'commission_percentage': openapi.Schema(
                                    type=openapi.TYPE_STRING,
                                    description='Formatted commission percentage',
                                    example="22.00%"
                                ),
                                'database_record_id': openapi.Schema(
                                    type=openapi.TYPE_INTEGER,
                                    description='Database record ID (if saved)',
                                    example=123
                                )
                            }
                        ),
                        'api_response_time': openapi.Schema(type=openapi.TYPE_STRING, example="1.23s"),
                        'generated_at': openapi.Schema(type=openapi.TYPE_STRING, example="2024-01-15T10:30:00Z")
                    }
                )
            ),
            400: openapi.Response(
                description="Invalid request parameters",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'error': openapi.Schema(type=openapi.TYPE_STRING, example="Missing required field: campaign_id")
                    }
                )
            ),
            500: openapi.Response(
                description="TikTok API error or internal server error",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'error': openapi.Schema(type=openapi.TYPE_STRING, example="TikTok API error: Invalid campaign_id")
                    }
                )
            )
        },
        tags=['🔗 Affiliate Links']
    )
    def post(self, request):
        """Generate affiliate link for campaign product"""
        start_time = timezone.now()

        try:
            # Validate required fields
            campaign_id = request.data.get('campaign_id')
            product_id = request.data.get('product_id')
            creator_commission_rate = request.data.get('creator_commission_rate')

            if not campaign_id:
                return Response(
                    {"error": "Missing required field: campaign_id"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not product_id:
                return Response(
                    {"error": "Missing required field: product_id"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not creator_commission_rate:
                return Response(
                    {"error": "Missing required field: creator_commission_rate"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Validate commission rate
            try:
                commission_rate = int(creator_commission_rate)
                if commission_rate < 100 or commission_rate > 5000:
                    return Response(
                        {"error": "creator_commission_rate must be between 100 (1.00%) and 5000 (50.00%)"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except (ValueError, TypeError):
                return Response(
                    {"error": "creator_commission_rate must be a valid integer"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Optional fields
            creator = request.data.get('creator', 'test_creator')
            discord_id = request.data.get('discord_id', '000000000000000000')
            save_to_database = request.data.get('save_to_database', False)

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
                'commission_percentage': f"{commission_rate/100:.2f}%",
                'creator': creator,
                'discord_id': discord_id
            }

            # Save to database if requested
            database_record_id = None
            if save_to_database:
                try:
                    # Try to find an existing sample product match
                    from tiktok.models import SampleProductMatch, AffiliateLink

                    sample_match = SampleProductMatch.objects.filter(
                        product_id=product_id,
                        creator=creator
                    ).first()

                    if sample_match:
                        # Create affiliate link record linked to the match
                        affiliate_service = AffiliateLinkService()
                        affiliate_link = affiliate_service._create_affiliate_link_record(
                            sample_match, link_result, commission_rate
                        )
                        database_record_id = affiliate_link.id
                        logger.info(f"💾 Saved to database with ID: {database_record_id}")
                    else:
                        # Create standalone affiliate link record
                        affiliate_link = AffiliateLink.objects.create(
                            product_id=product_id,
                            campaign_id=campaign_id,
                            creator=creator,
                            discord_id=discord_id,
                            used_commission_rate=commission_rate,
                            affiliate_link=link_result['affiliate_link'],
                            link_id=link_result.get('link_id', ''),
                            product_name=f"Test Product {product_id}",
                            shop_name="Test Shop",
                            raw_api_response=link_result.get('raw_response', {})
                        )
                        database_record_id = affiliate_link.id
                        logger.info(f"💾 Saved standalone record with ID: {database_record_id}")

                except Exception as db_error:
                    logger.warning(f"⚠️ Failed to save to database: {str(db_error)}")
                    # Don't fail the entire request if database save fails

            if database_record_id:
                response_data['database_record_id'] = database_record_id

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
