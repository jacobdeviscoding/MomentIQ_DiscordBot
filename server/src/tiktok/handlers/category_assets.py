from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import SellerAPI
from ..serializers.category_assets import CategoryAssetRequestSerializer
from ..services.partner import PartnerService


class CategoryAssetHandler(ResponseMixin):
    def __init__(self) -> None:
        self.seller_api = SellerAPI()
        self.partner_service = PartnerService()

    def get_and_save_category_assets(self, request):
        """
        Get authorized category assets from TikTok API and save them to database.
        
        Args:
            request: HTTP request containing discord_id
            
        Returns:
            Response with category assets data and saved information
        """
        try:
            serializer = CategoryAssetRequestSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )
            
            discord_id = serializer.validated_data.get("discord_id")
            
            # Call the TikTok API to get category assets
            result = self.seller_api.get_authorized_category_assets(discord_id)
            
            # Extract category assets from response
            category_assets_data = result.get("data", {}).get("category_assets", [])
            
            if not category_assets_data:
                return self.failure_response(
                    message="No category assets found",
                    status=status.HTTP_404_NOT_FOUND,
                )
            
            # Save category assets to database
            saved_assets = self.partner_service.save_category_assets(discord_id, category_assets_data)
            
            # Extract ciphers for easy access
            ciphers = [asset.cipher for asset in saved_assets]
            
            logger.info(f"Successfully retrieved and saved category assets for user {discord_id}")
            logger.info(f"Saved {len(saved_assets)} category assets with ciphers: {ciphers}")
            
            # Prepare response data
            response_data = {
                "category_assets": category_assets_data,
                "saved_assets": [
                    {
                        "cipher": asset.cipher,
                        "target_market": asset.target_market,
                        "category_id": asset.category_id,
                        "category_name": asset.category_name,
                        "created_at": asset.created_at,
                        "updated_at": asset.updated_at
                    }
                    for asset in saved_assets
                ],
                "ciphers": ciphers,
                "total_saved": len(saved_assets)
            }
            
            return self.success_response(
                data=response_data,
                message=f"Category assets retrieved and saved successfully. Saved {len(saved_assets)} assets with ciphers: {', '.join(ciphers)}"
            )
            
        except ValidationError as e:
            logger.error(f"Validation error in get_and_save_category_assets: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"validation_error": str(e)},
            )
        except Exception as e:
            logger.error(f"Error in get_and_save_category_assets: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )

    def get_saved_category_assets(self, request):
        """
        Get saved category assets from database.
        
        Args:
            request: HTTP request containing discord_id
            
        Returns:
            Response with saved category assets
        """
        try:
            serializer = CategoryAssetRequestSerializer(data=request.query_params)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )
            
            discord_id = serializer.validated_data.get("discord_id")
            
            # Get saved category assets from database
            saved_assets = self.partner_service.get_category_assets(discord_id)
            
            if not saved_assets:
                return self.failure_response(
                    message=f"No saved category assets found for user {discord_id}",
                    status=status.HTTP_404_NOT_FOUND,
                )
            
            # Extract ciphers for easy access
            ciphers = [asset.cipher for asset in saved_assets]
            
            logger.info(f"Retrieved {len(saved_assets)} saved category assets for user {discord_id}")
            
            # Prepare response data
            response_data = {
                "saved_assets": [
                    {
                        "cipher": asset.cipher,
                        "target_market": asset.target_market,
                        "category_id": asset.category_id,
                        "category_name": asset.category_name,
                        "created_at": asset.created_at,
                        "updated_at": asset.updated_at
                    }
                    for asset in saved_assets
                ],
                "ciphers": ciphers,
                "total_saved": len(saved_assets)
            }
            
            return self.success_response(
                data=response_data,
                message=f"Retrieved {len(saved_assets)} saved category assets with ciphers: {', '.join(ciphers)}"
            )
            
        except ValidationError as e:
            logger.error(f"Validation error in get_saved_category_assets: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"validation_error": str(e)},
            )
        except Exception as e:
            logger.error(f"Error in get_saved_category_assets: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )
