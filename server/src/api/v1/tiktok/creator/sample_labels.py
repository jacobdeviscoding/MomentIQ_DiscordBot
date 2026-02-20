from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from core.responses import ResponseMixin
from core.constants import TIKTOK_CREATOR
from core.logger import logger
from integration.tiktok import CreatorAPI


class GetSampleLabelView(APIView, ResponseMixin):
    """
    Check if a creator can apply for a free sample of a product.

    Returns sample application status and eligibility information.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CREATOR],
        operation_id="get_sample_label",
        summary="Get Sample Label",
        description="""
Check if a creator can apply for a free sample of a product.

**When Creators CAN Request Samples:**
- `can_apply`: true
- `reach_limit`: false
- `status`: 'TO_APPLY'
- `application_id`: null/undefined

**Response Fields:**
- `can_request_sample`: Computed boolean - True if all conditions above are met
- `can_apply`: Whether the product offers free samples
- `reach_limit`: Whether creator has reached their sample limit
- `status`: Application status (TO_APPLY, ONGOING, COMPLETED, etc.)
- `application_id`: If already applied, the application ID
- `sample_product`: SKU details including price and properties
        """,
        parameters=[
            OpenApiParameter(
                name="discord_id",
                description="Discord ID of the creator",
                type=OpenApiTypes.STR,
                required=True,
            ),
            OpenApiParameter(
                name="product_id",
                description="TikTok product ID to check sample eligibility",
                type=OpenApiTypes.STR,
                required=True,
            ),
        ],
        responses={
            200: {
                "description": "Sample label retrieved successfully",
                "content": {
                    "application/json": {
                        "example": {
                            "success": True,
                            "message": "Sample label retrieved successfully",
                            "data": {
                                "product_id": "1729480364147774364",
                                "can_apply": True,
                                "status": "TO_APPLY",
                                "application_id": None,
                                "reach_limit": False,
                                "can_request_sample": True,
                                "sample_product": {
                                    "sample_sku_list": [
                                        {
                                            "id": "1731055098570377347",
                                            "price": {
                                                "amount": "7588986",
                                                "currency": "USD"
                                            },
                                            "is_available": True
                                        }
                                    ]
                                }
                            }
                        }
                    }
                }
            },
            400: {"description": "Missing required parameters"},
            500: {"description": "Internal server error"},
        },
    )
    def get(self, request):
        discord_id = request.query_params.get("discord_id")
        product_id = request.query_params.get("product_id")

        if not discord_id:
            return self.failure_response(message="discord_id is required", status=400)

        if not product_id:
            return self.failure_response(message="product_id is required", status=400)

        try:
            creator_api = CreatorAPI()
            result = creator_api.get_sample_label(
                discord_id=discord_id,
                product_id=product_id,
            )

            if not result.get("success"):
                return self.failure_response(
                    message=result.get("error", "Failed to get sample label"),
                    status=400
                )

            # Remove raw_response from result to keep response clean
            result.pop("raw_response", None)
            result.pop("success", None)

            return self.success_response(
                message="Sample label retrieved successfully",
                data=result
            )

        except Exception as e:
            logger.error(f"Error getting sample label: {str(e)}")
            return self.failure_response(message=str(e), status=500)


class GenerateAffiliateSharingLinkView(APIView, ResponseMixin):
    """
    Generate affiliate sharing link (deep link) for a product.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CREATOR],
        operation_id="generate_affiliate_sharing_link",
        summary="Generate Affiliate Sharing Link",
        description="""
Generate affiliate sharing link (deep link) for a product.

This API generates shareable links that creators can use to promote products.

**Link Types:**
- `TOKO`: Tokopedia link
- `TIKTOK`: TikTok link

**Response includes:**
- `sharing_link`: Web URL for sharing
- `deep_link`: Deep link to open in app
- `one_link`: OneLink URL for cross-platform
        """,
        parameters=[
            OpenApiParameter(
                name="discord_id",
                description="Discord ID of the creator",
                type=OpenApiTypes.STR,
                required=True,
            ),
            OpenApiParameter(
                name="product_id",
                description="TikTok product ID",
                type=OpenApiTypes.STR,
                required=True,
            ),
            OpenApiParameter(
                name="campaign_id",
                description="Campaign ID for the affiliate link",
                type=OpenApiTypes.STR,
                required=True,
            ),
            OpenApiParameter(
                name="link_type",
                description="Type of link to generate (TOKO, TIKTOK). Default: TOKO",
                type=OpenApiTypes.STR,
                required=False,
            ),
        ],
        responses={
            200: {
                "description": "Sharing link generated successfully",
                "content": {
                    "application/json": {
                        "example": {
                            "success": True,
                            "message": "Sharing link generated successfully",
                            "data": {
                                "product_id": "7362840009596339971",
                                "material_id": "7362840009596339971",
                                "sharing_link": "https://www.tiktok.com/view/product/...",
                                "deep_link": "snssdk1180://ec/pdp?...",
                                "one_link": "https://snssdk1180.onelink.me/..."
                            }
                        }
                    }
                }
            },
            400: {"description": "Missing required parameters or generation failed"},
            500: {"description": "Internal server error"},
        },
    )
    def get(self, request):
        discord_id = request.query_params.get("discord_id")
        product_id = request.query_params.get("product_id")
        campaign_id = request.query_params.get("campaign_id")
        link_type = request.query_params.get("link_type", "TOKO")

        if not discord_id:
            return self.failure_response(message="discord_id is required", status=400)

        if not product_id:
            return self.failure_response(message="product_id is required", status=400)

        if not campaign_id:
            return self.failure_response(message="campaign_id is required", status=400)

        try:
            creator_api = CreatorAPI()
            result = creator_api.generate_affiliate_sharing_link(
                discord_id=discord_id,
                product_id=product_id,
                campaign_id=campaign_id,
                link_type=link_type,
            )

            if not result.get("success"):
                return self.failure_response(
                    message=result.get("error", "Failed to generate sharing link"),
                    status=400
                )

            # Remove raw_response from result
            result.pop("raw_response", None)
            result.pop("success", None)

            return self.success_response(
                message="Sharing link generated successfully",
                data=result
            )

        except Exception as e:
            logger.error(f"Error generating sharing link: {str(e)}")
            return self.failure_response(message=str(e), status=500)


class GetSampleLabelWithDeepLinkView(APIView, ResponseMixin):
    """
    Check sample eligibility AND auto-generate deep link if eligible.

    Combines get_sample_label and generate_affiliate_sharing_link into one call.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_CREATOR],
        operation_id="get_sample_label_with_deep_link",
        summary="Get Sample Label with Deep Link",
        description="""
Check if a creator can apply for a free sample AND automatically generate deep link if eligible.

**This endpoint combines two operations:**
1. Check sample eligibility (get_sample_label)
2. If eligible AND campaign_id provided, generate deep link

**When deep link is generated:**
- `can_apply`: true
- `reach_limit`: false
- `status`: 'TO_APPLY'
- `application_id`: null
- `campaign_id`: provided

**Response includes all sample label fields PLUS:**
- `link_generated`: Boolean - whether deep link was generated
- `sharing_link`: Web URL (if generated)
- `deep_link`: Deep link for app (if generated)
- `one_link`: OneLink URL (if generated)
- `link_error`: Error message if link generation failed
        """,
        parameters=[
            OpenApiParameter(
                name="discord_id",
                description="Discord ID of the creator",
                type=OpenApiTypes.STR,
                required=True,
            ),
            OpenApiParameter(
                name="product_id",
                description="TikTok product ID to check",
                type=OpenApiTypes.STR,
                required=True,
            ),
            OpenApiParameter(
                name="campaign_id",
                description="Campaign ID for generating deep link (required for link generation)",
                type=OpenApiTypes.STR,
                required=False,
            ),
            OpenApiParameter(
                name="link_type",
                description="Type of link to generate (TOKO, TIKTOK). Default: TOKO",
                type=OpenApiTypes.STR,
                required=False,
            ),
        ],
        responses={
            200: {
                "description": "Sample label retrieved with deep link",
                "content": {
                    "application/json": {
                        "example": {
                            "success": True,
                            "message": "Sample label retrieved successfully",
                            "data": {
                                "product_id": "1729480364147774364",
                                "can_apply": True,
                                "status": "TO_APPLY",
                                "application_id": None,
                                "reach_limit": False,
                                "can_request_sample": True,
                                "link_generated": True,
                                "sharing_link": "https://www.tiktok.com/view/product/...",
                                "deep_link": "snssdk1180://ec/pdp?...",
                                "one_link": "https://snssdk1180.onelink.me/..."
                            }
                        }
                    }
                }
            },
            400: {"description": "Missing required parameters"},
            500: {"description": "Internal server error"},
        },
    )
    def get(self, request):
        discord_id = request.query_params.get("discord_id")
        product_id = request.query_params.get("product_id")
        campaign_id = request.query_params.get("campaign_id")
        link_type = request.query_params.get("link_type", "TOKO")

        if not discord_id:
            return self.failure_response(message="discord_id is required", status=400)

        if not product_id:
            return self.failure_response(message="product_id is required", status=400)

        try:
            creator_api = CreatorAPI()
            result = creator_api.get_sample_label_with_deep_link(
                discord_id=discord_id,
                product_id=product_id,
                campaign_id=campaign_id,
                link_type=link_type,
            )

            if not result.get("success"):
                return self.failure_response(
                    message=result.get("error", "Failed to get sample label"),
                    status=400
                )

            # Remove raw_response from result
            result.pop("raw_response", None)
            result.pop("success", None)

            return self.success_response(
                message="Sample label retrieved successfully",
                data=result
            )

        except Exception as e:
            logger.error(f"Error getting sample label with deep link: {str(e)}")
            return self.failure_response(message=str(e), status=500)

