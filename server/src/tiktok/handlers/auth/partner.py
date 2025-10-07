from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from tiktok.services.tiktok_creator import PartnerAuthService
from tiktok.commons import prepare_partner_auth_link
from core.models import User
from tiktok.models import PartnerAuthInfo


class TikTokPartnerAuthHandler(ResponseMixin):
    def __init__(self) -> None:
        self.partner_auth_service = PartnerAuthService()

    def tiktok_partner_auth_verify(self, request):
        """
        Verify TikTok Partner authentication status for a user.
        
        Args:
            request: HTTP request containing discord_id parameter
            
        Returns:
            Response with authentication status or authorization link
        """
        try:
            discord_id = request.query_params.get("discord_id")
            
            if not discord_id:
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors={"discord_id": "Discord ID is required"},
                )
            
            # Check if partner auth info exists (global, not user-specific)
            try:
                # Partner auth is global, so we check if any partner auth exists
                partner_auth_info = self.partner_auth_service.get_partner_auth_info(discord_id)

                # Partner auth exists
                logger.info(f"Partner authentication exists for request from user {discord_id}")
                return self.success_response(
                    data={
                        "authenticated": True,
                        "shop_name": partner_auth_info.shop_name,
                        "shop_id": partner_auth_info.shop_id,
                        "shop_cipher": partner_auth_info.shop_cipher,
                    },
                    message="Partner is already authenticated with TikTok Shop."
                )

            except ValueError:
                # No partner auth info exists
                auth_link = prepare_partner_auth_link(discord_id)
                logger.info(f"Partner authentication needed for request from user {discord_id}")
                return self.success_response(
                    data={
                        "authenticated": False,
                        "auth_link": auth_link,
                        "callback_url": f"{request.build_absolute_uri('/').rstrip('/')}/v1/tiktok/auth/partner-callback/"
                    },
                    message="Please authorize the partner with TikTok Shop first."
                )
                
        except Exception as e:
            logger.error(f"Error in tiktok_partner_auth_verify: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def get_partner_info(self, request):
        """
        Get partner authentication information for a user.
        
        Args:
            request: HTTP request containing discord_id parameter
            
        Returns:
            Response with partner information
        """
        try:
            discord_id = request.query_params.get("discord_id")
            
            if not discord_id:
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors={"discord_id": "Discord ID is required"},
                )
            
            # Get partner auth info
            partner_auth_info = self.partner_auth_service.get_partner_auth_info(discord_id)
            
            response_data = {
                "discord_id": discord_id,
                "shop_name": partner_auth_info.shop_name,
                "shop_id": partner_auth_info.shop_id,
                "shop_cipher": partner_auth_info.shop_cipher,
                "access_token": partner_auth_info.access_token[:10] + "..." if partner_auth_info.access_token else None,
                "created_at": partner_auth_info.created_at,
                "updated_at": partner_auth_info.updated_at
            }
            
            logger.info(f"Retrieved partner info for user {discord_id}")
            
            return self.success_response(
                data=response_data,
                message=f"Partner info retrieved successfully. Shop: {partner_auth_info.shop_name} (ID: {partner_auth_info.shop_id})"
            )
            
        except ValueError as e:
            logger.error(f"Partner auth info not found: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_404_NOT_FOUND,
                errors={"error": str(e)},
            )
        except Exception as e:
            logger.error(f"Error in get_partner_info: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )
