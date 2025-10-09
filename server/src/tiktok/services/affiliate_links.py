from typing import List, Dict, Any, Optional
from django.db import transaction, models
from django.utils import timezone
from core.logger import logger
from tiktok.models import SampleProductMatch, AffiliateLink


class AffiliateLinkService:
    """
    Service class for generating and managing affiliate links.
    
    This service automatically generates affiliate links when campaign commission
    rates are higher than sample commission rates, using the higher rate.
    """
    
    def generate_links_for_better_commissions(self, limit: Optional[int] = None) -> Dict[str, Any]:
        """
        Generate affiliate links for matches where campaign commission > sample commission.
        
        Args:
            limit: Optional limit on number of matches to process
            
        Returns:
            Dict with generation statistics
        """
        logger.info("🔗 Starting affiliate link generation for better commissions")
        
        # Find matches where campaign commission is higher than sample commission
        matches_query = SampleProductMatch.objects.filter(
            sample_commission_rate__isnull=False,
            campaign_total_commission_rate__isnull=False,
            campaign_total_commission_rate__gt=models.F('sample_commission_rate'),
            match_status='ACTIVE'
        ).exclude(
            # Exclude matches that already have affiliate links
            affiliate_links__isnull=False
        )
        
        if limit:
            matches_query = matches_query[:limit]
            logger.info(f"📊 Limited to {limit} matches for processing")
        
        matches = list(matches_query)
        
        if not matches:
            logger.warning("⚠️ No matches found with better campaign commissions")
            return {
                "total_matches": 0,
                "links_generated": 0,
                "links_failed": 0,
                "errors": []
            }
        
        logger.info(f"📋 Processing {len(matches)} matches with better campaign commissions")
        
        links_generated = 0
        links_failed = 0
        errors = []
        
        # Import here to avoid circular imports
        from integration.tiktok import PartnerAPI
        
        partner_api = PartnerAPI()
        
        with transaction.atomic():
            for i, match in enumerate(matches, 1):
                try:
                    logger.info(f"🔗 Processing match {i}/{len(matches)}: {match.creator} - {match.product_name[:50]}")
                    logger.info(f"💰 Sample rate: {match.sample_commission_rate/100:.2f}%, Campaign rate: {match.campaign_total_commission_rate/100:.2f}%")
                    
                    # Use the higher campaign commission rate
                    commission_rate_to_use = match.campaign_total_commission_rate
                    
                    # Generate the affiliate link
                    link_result = partner_api.generate_affiliate_link(
                        campaign_id=match.campaign_id,
                        product_id=match.product_id,
                        creator_commission_rate=commission_rate_to_use
                    )
                    
                    # Create AffiliateLink record
                    affiliate_link = self._create_affiliate_link_record(match, link_result, commission_rate_to_use)
                    
                    links_generated += 1
                    logger.info(f"✅ Generated affiliate link for {match.creator}: {affiliate_link.affiliate_link[:50]}...")
                    
                except Exception as link_error:
                    error_msg = f"Failed to generate link for {match.creator} - {match.product_id}: {str(link_error)}"
                    logger.error(f"❌ {error_msg}")
                    errors.append(error_msg)
                    links_failed += 1
        
        result = {
            "total_matches": len(matches),
            "links_generated": links_generated,
            "links_failed": links_failed,
            "errors": errors
        }
        
        logger.info(f"🎉 Affiliate link generation completed: {result}")
        return result
    
    def _create_affiliate_link_record(
        self, 
        match: SampleProductMatch, 
        link_result: Dict[str, Any], 
        used_commission_rate: int
    ) -> AffiliateLink:
        """
        Create an AffiliateLink record from the match and API result.
        
        Args:
            match: The SampleProductMatch that triggered link generation
            link_result: Result from the TikTok API
            used_commission_rate: The commission rate that was used
            
        Returns:
            Created AffiliateLink instance
        """
        affiliate_link = AffiliateLink.objects.create(
            product_id=match.product_id,
            campaign_id=match.campaign_id,
            creator=match.creator,
            discord_id=match.discord_id,
            sample_commission_rate=match.sample_commission_rate,
            campaign_commission_rate=match.campaign_total_commission_rate,
            used_commission_rate=used_commission_rate,
            affiliate_link=link_result["affiliate_link"],
            link_id=link_result.get("link_id", ""),
            product_name=match.product_name,
            shop_name=match.shop_name,
            category_name=match.category_name,
            lowest_price_amount=match.lowest_price_amount,
            lowest_price_currency=match.lowest_price_currency,
            highest_price_amount=match.highest_price_amount,
            highest_price_currency=match.highest_price_currency,
            sample_product_match=match,
            raw_api_response=link_result.get("raw_response", {})
        )
        
        return affiliate_link
    
    def get_links_by_creator(self, creator: str) -> List[AffiliateLink]:
        """Get all affiliate links for a specific creator"""
        return list(AffiliateLink.objects.filter(creator=creator, link_status='ACTIVE'))
    
    def get_links_by_discord_id(self, discord_id: str) -> List[AffiliateLink]:
        """Get all affiliate links for a specific Discord ID"""
        return list(AffiliateLink.objects.filter(discord_id=discord_id, link_status='ACTIVE'))
    
    def get_active_links(self) -> List[AffiliateLink]:
        """Get all active affiliate links"""
        return list(AffiliateLink.objects.filter(link_status='ACTIVE'))
    
    def get_links_by_shop(self, shop_name: str) -> List[AffiliateLink]:
        """Get all affiliate links for a specific shop"""
        return list(AffiliateLink.objects.filter(shop_name=shop_name, link_status='ACTIVE'))
    
    def get_high_commission_links(self, min_commission_rate: int = 2000) -> List[AffiliateLink]:
        """Get links with commission rates above threshold (default 20%)"""
        return list(AffiliateLink.objects.filter(
            used_commission_rate__gte=min_commission_rate,
            link_status='ACTIVE'
        ))
    
    def get_link_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics about affiliate links"""
        total_links = AffiliateLink.objects.count()
        active_links = AffiliateLink.objects.filter(link_status='ACTIVE').count()
        used_links = AffiliateLink.objects.filter(usage_count__gt=0).count()
        
        # Average commission rates
        from django.db.models import Avg
        avg_commission = AffiliateLink.objects.aggregate(
            avg_used_rate=Avg('used_commission_rate'),
            avg_sample_rate=Avg('sample_commission_rate'),
            avg_campaign_rate=Avg('campaign_commission_rate')
        )
        
        return {
            "total_links": total_links,
            "active_links": active_links,
            "used_links": used_links,
            "unused_links": active_links - used_links,
            "unique_creators": AffiliateLink.objects.values('creator').distinct().count(),
            "unique_campaigns": AffiliateLink.objects.values('campaign_id').distinct().count(),
            "unique_shops": AffiliateLink.objects.values('shop_name').distinct().count(),
            "unique_products": AffiliateLink.objects.values('product_id').distinct().count(),
            "average_used_commission_rate": avg_commission['avg_used_rate'],
            "average_sample_commission_rate": avg_commission['avg_sample_rate'],
            "average_campaign_commission_rate": avg_commission['avg_campaign_rate']
        }
    
    def cleanup_old_links(self, days_old: int = 90) -> int:
        """Remove affiliate links older than specified days"""
        from datetime import timedelta
        cutoff_date = timezone.now() - timedelta(days=days_old)
        
        old_links = AffiliateLink.objects.filter(generated_at__lt=cutoff_date)
        count = old_links.count()
        old_links.delete()
        
        logger.info(f"🧹 Cleaned up {count} affiliate links older than {days_old} days")
        return count
    
    def mark_link_as_used(self, link_id: int) -> bool:
        """Mark an affiliate link as used"""
        try:
            link = AffiliateLink.objects.get(id=link_id)
            link.mark_as_used()
            logger.info(f"✅ Marked affiliate link {link_id} as used")
            return True
        except AffiliateLink.DoesNotExist:
            logger.error(f"❌ Affiliate link {link_id} not found")
            return False
    
    def deactivate_links_for_creator(self, creator: str) -> int:
        """Deactivate all links for a specific creator"""
        links = AffiliateLink.objects.filter(creator=creator, link_status='ACTIVE')
        count = links.count()
        links.update(link_status='INACTIVE')
        
        logger.info(f"🔒 Deactivated {count} affiliate links for creator {creator}")
        return count
