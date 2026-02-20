from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from core.responses import ResponseMixin
from core.constants import TIKTOK_CREATOR
from core.logger import logger
from tiktok.models import TTCreator, CreatorReferral


class GetReferralLinkView(APIView, ResponseMixin):
    """Get the referral link for a creator."""
    permission_classes = [AllowAny]
    
    @extend_schema(
        tags=[TIKTOK_CREATOR],
        operation_id="get_referral_link",
        summary="Get Referral Link",
        description="Get the referral link for a creator. Other creators who authorize via this link will be tracked as referrals.",
        parameters=[
            OpenApiParameter(
                name="discord_id",
                description="Discord ID of the creator",
                type=OpenApiTypes.STR,
                required=True,
            )
        ],
        responses={
            200: {"description": "Referral link retrieved successfully"},
            404: {"description": "Creator not found"},
        },
    )
    def get(self, request):
        discord_id = request.query_params.get("discord_id")
        
        if not discord_id:
            return self.failure_response(message="discord_id is required", status=400)
        
        try:
            creator = TTCreator.objects.select_related('discord_id').get(
                discord_id__discord_id=discord_id
            )
            
            referral_link = f"https://api.bemomentiq.com/v1/tiktok/auth/start/?ref={creator.creator_user_id}"
            
            return self.success_response(
                message="Referral link retrieved successfully",
                data={
                    "referral_link": referral_link,
                    "creator_user_id": creator.creator_user_id,
                    "username": creator.username,
                }
            )
        except TTCreator.DoesNotExist:
            return self.failure_response(message="Creator not found", status=404)


class GetMyReferralsView(APIView, ResponseMixin):
    """Get all referrals made by a creator."""
    permission_classes = [AllowAny]
    
    @extend_schema(
        tags=[TIKTOK_CREATOR],
        operation_id="get_my_referrals",
        summary="Get My Referrals",
        description="Get all creators who signed up via your referral link.",
        parameters=[
            OpenApiParameter(
                name="discord_id",
                description="Discord ID of the creator",
                type=OpenApiTypes.STR,
                required=True,
            ),
            OpenApiParameter(
                name="status",
                description="Filter by referral status (pending, completed, expired)",
                type=OpenApiTypes.STR,
                required=False,
            ),
            OpenApiParameter(
                name="limit",
                description="Number of referrals to return (default: 50)",
                type=OpenApiTypes.INT,
                required=False,
            ),
            OpenApiParameter(
                name="offset",
                description="Number of referrals to skip (default: 0)",
                type=OpenApiTypes.INT,
                required=False,
            ),
        ],
        responses={
            200: {"description": "Referrals retrieved successfully"},
            404: {"description": "Creator not found"},
        },
    )
    def get(self, request):
        discord_id = request.query_params.get("discord_id")
        status_filter = request.query_params.get("status")
        limit = int(request.query_params.get("limit", 50))
        offset = int(request.query_params.get("offset", 0))
        
        if not discord_id:
            return self.failure_response(message="discord_id is required", status=400)
        
        try:
            creator = TTCreator.objects.select_related('discord_id').get(
                discord_id__discord_id=discord_id
            )
            
            # Get referrals
            referrals = CreatorReferral.objects.filter(referrer=creator)
            
            if status_filter:
                referrals = referrals.filter(status=status_filter)
            
            total = referrals.count()
            referrals = referrals.select_related('referred')[offset:offset + limit]
            
            referrals_data = []
            for ref in referrals:
                referrals_data.append({
                    "id": ref.id,
                    "referred_username": ref.referred.username if ref.referred else None,
                    "referred_display_name": ref.referred.display_name if ref.referred else None,
                    "referred_creator_user_id": ref.referred_creator_user_id,
                    "status": ref.status,
                    "created_at": ref.created_at.isoformat(),
                    "completed_at": ref.completed_at.isoformat() if ref.completed_at else None,
                })
            
            # Get stats
            stats = CreatorReferral.get_referrer_stats(creator)
            
            return self.success_response(
                message="Referrals retrieved successfully",
                data={
                    "referrals": referrals_data,
                    "stats": stats,
                    "pagination": {
                        "total": total,
                        "limit": limit,
                        "offset": offset,
                        "has_next": offset + limit < total,
                    }
                }
            )
        except TTCreator.DoesNotExist:
            return self.failure_response(message="Creator not found", status=404)

