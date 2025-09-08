from django.db import transaction
from core.logger import logger
from core.models import User
from ..models import PartnerInfo, CategoryAsset
from typing import List, Dict, Any


class PartnerService:
    """Service for managing TikTok Partner information."""

    @transaction.atomic
    def save_category_assets(self, discord_id: str, category_assets_data: List[Dict[str, Any]]) -> List[CategoryAsset]:
        """
        Save category assets to the database.
        
        Args:
            discord_id: Discord ID of the user
            category_assets_data: List of category asset data from TikTok API
            
        Returns:
            List of saved CategoryAsset objects
        """
        try:
            # Get or create user
            user, _ = User.objects.get_or_create(discord_id=discord_id)
            
            # Get or create partner info
            partner_info, created = PartnerInfo.objects.get_or_create(discord_id=user)
            
            if created:
                logger.info(f"Created new partner info for user {discord_id}")
            
            saved_assets = []
            
            # Clear existing category assets for this partner
            CategoryAsset.objects.filter(partner_info=partner_info).delete()
            logger.info(f"Cleared existing category assets for user {discord_id}")
            
            # Save new category assets
            for asset_data in category_assets_data:
                category_asset = CategoryAsset.objects.create(
                    partner_info=partner_info,
                    cipher=asset_data.get("cipher"),
                    target_market=asset_data.get("target_market"),
                    category_id=asset_data.get("category", {}).get("id"),
                    category_name=asset_data.get("category", {}).get("name")
                )
                saved_assets.append(category_asset)
                logger.info(f"Saved category asset: {category_asset.category_name} ({category_asset.cipher})")
            
            logger.info(f"Successfully saved {len(saved_assets)} category assets for user {discord_id}")
            return saved_assets
            
        except Exception as e:
            logger.error(f"Error saving category assets for user {discord_id}: {str(e)}")
            raise

    def get_category_assets(self, discord_id: str) -> List[CategoryAsset]:
        """
        Get saved category assets for a user.
        
        Args:
            discord_id: Discord ID of the user
            
        Returns:
            List of CategoryAsset objects
        """
        try:
            user = User.objects.get(discord_id=discord_id)
            partner_info = user.tiktok_partner
            return list(partner_info.category_assets.all())
        except (User.DoesNotExist, PartnerInfo.DoesNotExist):
            return []

    def get_category_ciphers(self, discord_id: str) -> List[str]:
        """
        Get list of category asset ciphers for a user.
        
        Args:
            discord_id: Discord ID of the user
            
        Returns:
            List of cipher strings
        """
        category_assets = self.get_category_assets(discord_id)
        return [asset.cipher for asset in category_assets]
