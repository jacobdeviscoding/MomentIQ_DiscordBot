from typing import List, Dict, Any, Optional
from django.db import transaction
from django.utils import timezone
from core.logger import logger
from tiktok.models import NewSampleApplication, CampaignProduct, SampleProductMatch


class SampleProductMatchingService:
    """
    Service class for matching sample applications with campaign products.
    
    This service finds matches between sample product IDs from new sample applications
    and product IDs from campaign products, then creates SampleProductMatch records.
    """
    
    def match_new_sample_applications(self, limit: Optional[int] = None) -> Dict[str, Any]:
        """
        Find and create matches for new sample applications.
        
        Args:
            limit: Optional limit on number of sample applications to process
            
        Returns:
            Dict with matching statistics
        """
        logger.info("🔍 Starting sample product matching process")
        
        # Get new sample applications (you may want to filter by date or status)
        sample_apps_query = NewSampleApplication.objects.all()
        
        if limit:
            sample_apps_query = sample_apps_query[:limit]
            logger.info(f"📊 Limited to {limit} sample applications for processing")
        
        sample_applications = list(sample_apps_query)
        
        if not sample_applications:
            logger.warning("⚠️ No sample applications found to process")
            return {
                "total_sample_apps": 0,
                "matches_found": 0,
                "matches_created": 0,
                "matches_updated": 0,
                "no_matches": 0,
                "errors": []
            }
        
        logger.info(f"📋 Processing {len(sample_applications)} sample applications")
        
        matches_found = 0
        matches_created = 0
        matches_updated = 0
        no_matches = 0
        errors = []
        
        with transaction.atomic():
            for i, sample_app in enumerate(sample_applications, 1):
                try:
                    logger.debug(f"🔍 Processing sample app {i}/{len(sample_applications)}: {sample_app.sample_product_id}")
                    
                    # Search for matching campaign products
                    matching_products = CampaignProduct.objects.filter(
                        product_id=sample_app.sample_product_id
                    )
                    
                    if not matching_products.exists():
                        logger.debug(f"❌ No campaign product found for sample product ID: {sample_app.sample_product_id}")
                        no_matches += 1
                        continue
                    
                    # Process each matching product (there might be multiple campaigns with same product)
                    for campaign_product in matching_products:
                        try:
                            match_result = self._create_or_update_match(sample_app, campaign_product)
                            
                            if match_result['created']:
                                matches_created += 1
                                logger.info(f"✅ Created new match: {sample_app.creator} - {campaign_product.name[:50]}")
                            elif match_result['updated']:
                                matches_updated += 1
                                logger.info(f"🔄 Updated existing match: {sample_app.creator} - {campaign_product.name[:50]}")
                            
                            matches_found += 1
                            
                        except Exception as match_error:
                            error_msg = f"Failed to create match for sample app {sample_app.sample_application_id} and product {campaign_product.product_id}: {str(match_error)}"
                            logger.error(f"❌ {error_msg}")
                            errors.append(error_msg)
                    
                except Exception as app_error:
                    error_msg = f"Failed to process sample application {sample_app.sample_application_id}: {str(app_error)}"
                    logger.error(f"❌ {error_msg}")
                    errors.append(error_msg)
        
        result = {
            "total_sample_apps": len(sample_applications),
            "matches_found": matches_found,
            "matches_created": matches_created,
            "matches_updated": matches_updated,
            "no_matches": no_matches,
            "errors": errors
        }
        
        logger.info(f"🎉 Sample product matching completed: {result}")
        return result
    
    def _create_or_update_match(self, sample_app: NewSampleApplication, campaign_product: CampaignProduct) -> Dict[str, bool]:
        """
        Create or update a sample product match.
        
        Args:
            sample_app: The sample application record
            campaign_product: The matching campaign product record
            
        Returns:
            Dict indicating if record was created or updated
        """
        # Calculate commission rate percentage
        commission_percentage = None
        if sample_app.commission_rate:
            commission_percentage = f"{sample_app.commission_rate / 100:.2f}%"
        
        # Prepare match data - handle creator field properly
        creator_value = ''
        discord_id_value = ''

        if sample_app.creator:
            # Creator is a ForeignKey to TTCreator, get the username
            if hasattr(sample_app.creator, 'username') and sample_app.creator.username:
                creator_value = sample_app.creator.username
            elif hasattr(sample_app.creator, '__str__'):
                creator_value = str(sample_app.creator)
            else:
                creator_value = str(sample_app.creator)

        # discord_id is a CharField in NewSampleApplication, but let's be safe
        if sample_app.discord_id:
            discord_id_value = str(sample_app.discord_id)
        elif sample_app.creator and hasattr(sample_app.creator, 'discord_id'):
            # Fallback: get discord_id from the TTCreator if not in NewSampleApplication
            if hasattr(sample_app.creator.discord_id, 'discord_id'):
                # TTCreator.discord_id is a OneToOneField to User, get the discord_id from User
                discord_id_value = str(sample_app.creator.discord_id.discord_id)
            else:
                discord_id_value = str(sample_app.creator.discord_id)

        # Log the extracted values for debugging
        logger.debug(f"🔍 Extracted creator: '{creator_value}' (type: {type(creator_value)})")
        logger.debug(f"🔍 Extracted discord_id: '{discord_id_value}' (type: {type(discord_id_value)})")

        match_data = {
            'creator': creator_value,
            'discord_id': discord_id_value,
            'sample_application_id': str(sample_app.sample_application_id) if sample_app.sample_application_id else '',
            'sample_product_id': str(sample_app.sample_product_id) if sample_app.sample_product_id else '',
            'campaign_id': campaign_product.campaign_id,
            'product_id': campaign_product.product_id,
            'product_name': campaign_product.name,
            'shop_name': campaign_product.shop_name,
            'sample_commission_rate': sample_app.commission_rate,
            'sample_commission_rate_percentage': commission_percentage,
            'campaign_total_commission_rate': campaign_product.total_commission_rate,
            'campaign_creator_commission_rate': campaign_product.creator_commission_rate,
            'campaign_partner_commission_rate': campaign_product.partner_commission_rate,
            'campaign_open_collaboration_commission_rate': campaign_product.open_collaboration_commission_rate,
            'category_id': campaign_product.category_id,
            'category_name': campaign_product.category_name,
            'review_status': campaign_product.review_status,
            'is_available': campaign_product.is_available,
            'lowest_price_amount': campaign_product.lowest_price_amount,
            'lowest_price_currency': campaign_product.lowest_price_currency,
            'highest_price_amount': campaign_product.highest_price_amount,
            'highest_price_currency': campaign_product.highest_price_currency,
            'inventory': campaign_product.inventory,
            'product_sales': campaign_product.product_sales,
            'sample_quota': campaign_product.sample_quota,
            'match_status': 'ACTIVE',
            'last_synced_at': timezone.now(),
            'sample_application_record': sample_app,
            'campaign_product_record': campaign_product,
        }
        
        # Use update_or_create to handle duplicates
        try:
            match, created = SampleProductMatch.objects.update_or_create(
                sample_application_id=str(sample_app.sample_application_id) if sample_app.sample_application_id else '',
                product_id=str(campaign_product.product_id) if campaign_product.product_id else '',
                defaults=match_data
            )
        except Exception as create_error:
            logger.error(f"❌ Failed to create/update SampleProductMatch:")
            logger.error(f"   Sample App ID: {sample_app.sample_application_id}")
            logger.error(f"   Product ID: {campaign_product.product_id}")
            logger.error(f"   Creator value: '{creator_value}' (type: {type(creator_value)})")
            logger.error(f"   Discord ID value: '{discord_id_value}' (type: {type(discord_id_value)})")
            logger.error(f"   Error: {str(create_error)}")
            raise create_error
        
        return {
            'created': created,
            'updated': not created,
            'match': match
        }
    
    def get_matches_by_creator(self, creator: str) -> List[SampleProductMatch]:
        """Get all matches for a specific creator"""
        return list(SampleProductMatch.objects.filter(creator=creator))
    
    def get_matches_by_discord_id(self, discord_id: str) -> List[SampleProductMatch]:
        """Get all matches for a specific Discord ID"""
        return list(SampleProductMatch.objects.filter(discord_id=discord_id))
    
    def get_active_matches(self) -> List[SampleProductMatch]:
        """Get all active matches"""
        return list(SampleProductMatch.objects.filter(match_status='ACTIVE'))
    
    def get_matches_by_campaign(self, campaign_id: str) -> List[SampleProductMatch]:
        """Get all matches for a specific campaign"""
        return list(SampleProductMatch.objects.filter(campaign_id=campaign_id))
    
    def get_matches_by_shop(self, shop_name: str) -> List[SampleProductMatch]:
        """Get all matches for a specific shop"""
        return list(SampleProductMatch.objects.filter(shop_name=shop_name))
    
    def get_approved_available_matches(self) -> List[SampleProductMatch]:
        """Get matches for approved and available products"""
        return list(SampleProductMatch.objects.filter(
            review_status='APPROVED',
            is_available=True,
            match_status='ACTIVE'
        ))
    
    def get_matching_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics about matches"""
        total_matches = SampleProductMatch.objects.count()
        active_matches = SampleProductMatch.objects.filter(match_status='ACTIVE').count()
        approved_matches = SampleProductMatch.objects.filter(review_status='APPROVED').count()
        available_matches = SampleProductMatch.objects.filter(is_available=True).count()
        
        return {
            "total_matches": total_matches,
            "active_matches": active_matches,
            "approved_matches": approved_matches,
            "available_matches": available_matches,
            "unique_creators": SampleProductMatch.objects.values('creator').distinct().count(),
            "unique_campaigns": SampleProductMatch.objects.values('campaign_id').distinct().count(),
            "unique_shops": SampleProductMatch.objects.values('shop_name').distinct().count(),
            "unique_products": SampleProductMatch.objects.values('product_id').distinct().count()
        }
    
    def cleanup_old_matches(self, days_old: int = 30) -> int:
        """Remove matches older than specified days"""
        from datetime import timedelta
        cutoff_date = timezone.now() - timedelta(days=days_old)
        
        old_matches = SampleProductMatch.objects.filter(match_date__lt=cutoff_date)
        count = old_matches.count()
        old_matches.delete()
        
        logger.info(f"🧹 Cleaned up {count} matches older than {days_old} days")
        return count
