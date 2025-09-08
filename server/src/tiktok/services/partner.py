from django.db import transaction
from core.logger import logger
from core.models import User
from ..models import PartnerInfo, CategoryAsset
from typing import List, Dict, Any, Optional


class PartnerService:
    """Service for managing TikTok Partner information."""

    @transaction.atomic
    def save_category_assets(self, discord_id: Optional[str], category_assets_data: List[Dict[str, Any]]) -> List[CategoryAsset]:
        """
        Save category assets to the database.

        Args:
            discord_id: Discord ID of the user (optional, not used for partner)
            category_assets_data: List of category asset data from TikTok API

        Returns:
            List of saved CategoryAsset objects
        """
        try:
            # For partner, we don't need a specific user - use global partner info
            # Get or create the first (global) partner info
            partner_info, created = PartnerInfo.objects.get_or_create(
                discord_id=None,
                defaults={}
            )

            if created:
                logger.info("Created new global partner info")

            saved_assets = []

            # Clear existing category assets for this partner
            CategoryAsset.objects.filter(partner_info=partner_info).delete()
            logger.info("Cleared existing category assets for partner")
            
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
            
            logger.info(f"Successfully saved {len(saved_assets)} category assets for partner")
            return saved_assets

        except Exception as e:
            logger.error(f"Error saving category assets for partner: {str(e)}")
            raise

    def get_category_assets(self, discord_id: Optional[str] = None) -> List[CategoryAsset]:
        """
        Get saved category assets for partner.

        Args:
            discord_id: Discord ID of the user (optional, not used for partner)

        Returns:
            List of CategoryAsset objects
        """
        try:
            partner_info = PartnerInfo.objects.filter(discord_id=None).first()
            if partner_info:
                return list(partner_info.category_assets.all())
            return []
        except PartnerInfo.DoesNotExist:
            return []

    def get_category_ciphers(self, discord_id: Optional[str] = None) -> List[str]:
        """
        Get list of category asset ciphers for partner.

        Args:
            discord_id: Discord ID of the user (optional, not used for partner)

        Returns:
            List of cipher strings
        """
        category_assets = self.get_category_assets(discord_id)
        return [asset.cipher for asset in category_assets]
