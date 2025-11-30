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

        # Get new sample applications from the last day only (not all historical records)
        from django.utils import timezone
        from datetime import timedelta

        # Filter for records detected in the last 24 hours
        last_day = timezone.now() - timedelta(days=1)
        sample_apps_query = NewSampleApplication.objects.filter(
            detected_at__gte=last_day
        ).order_by('-detected_at')

        logger.info(f"📅 Filtering sample applications detected since: {last_day.strftime('%Y-%m-%d %H:%M:%S UTC')}")

        if limit:
            sample_apps_query = sample_apps_query[:limit]
            logger.info(f"📊 Limited to {limit} sample applications for processing")

        sample_applications = list(sample_apps_query)

        return self._process_sample_applications(sample_applications, "new (last 24 hours)")

    def match_all_sample_applications(self, limit: Optional[int] = None, days_back: Optional[int] = None) -> Dict[str, Any]:
        """
        Find and create matches for ALL sample applications (historical data).

        Args:
            limit: Optional limit on number of sample applications to process
            days_back: Optional number of days to look back (if None, processes all historical data)

        Returns:
            Dict with matching statistics
        """
        logger.info("🔍 Starting FULL HISTORICAL sample product matching process")

        from django.utils import timezone
        from datetime import timedelta

        # Get ALL sample applications or filter by days_back
        if days_back:
            cutoff_date = timezone.now() - timedelta(days=days_back)
            sample_apps_query = NewSampleApplication.objects.filter(
                detected_at__gte=cutoff_date
            ).order_by('-detected_at')
            logger.info(f"📅 Processing sample applications from last {days_back} days (since: {cutoff_date.strftime('%Y-%m-%d %H:%M:%S UTC')})")
        else:
            sample_apps_query = NewSampleApplication.objects.all().order_by('-detected_at')
            logger.info("📅 Processing ALL historical sample applications (no date filter)")

        if limit:
            sample_apps_query = sample_apps_query[:limit]
            logger.info(f"📊 Limited to {limit} sample applications for processing")

        sample_applications = list(sample_apps_query)

        scope_description = f"all historical ({days_back} days back)" if days_back else "all historical (no limit)"
        return self._process_sample_applications(sample_applications, scope_description)

    def _process_sample_applications(self, sample_applications: List['NewSampleApplication'], scope_description: str) -> Dict[str, Any]:
        """
        Common method to process a list of sample applications for matching.

        Args:
            sample_applications: List of sample applications to process
            scope_description: Description of the scope for logging

        Returns:
            Dict with matching statistics
        """

        # Log statistics about filtering
        total_all_records = NewSampleApplication.objects.count()
        logger.info(f"📊 Found {len(sample_applications)} sample applications ({scope_description}) out of {total_all_records} total records")

        if not sample_applications:
            logger.warning(f"⚠️ No sample applications found for scope: {scope_description}")
            return {
                "total_sample_apps": 0,
                "matches_found": 0,
                "matches_created": 0,
                "matches_updated": 0,
                "no_matches": 0,
                "errors": [],
                "scope": scope_description
            }

        logger.info(f"📋 Processing {len(sample_applications)} sample applications ({scope_description})")

        matches_found = 0
        matches_created = 0
        matches_updated = 0
        no_matches = 0
        errors = []
        
        # Process each sample application individually with its own transaction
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

                # If there are multiple products with same product_id, choose the one with highest commission rate
                if matching_products.count() > 1:
                    logger.info(f"🔍 Found {matching_products.count()} duplicate products for ID {sample_app.sample_product_id}, selecting best commission rate")
                    # Order by total_commission_rate descending and take the first (highest)
                    campaign_product = matching_products.order_by('-total_commission_rate').first()
                    logger.info(f"✅ Selected product with {campaign_product.total_commission_rate/100:.2f}% commission from campaign {campaign_product.campaign_id}")
                else:
                    campaign_product = matching_products.first()

                # Process only the selected product (no loop needed now)
                try:
                    # Use individual transaction for each match creation
                    with transaction.atomic():
                        match_result = self._create_or_update_match(sample_app, campaign_product)

                        # Check if the match creation was successful
                        if match_result.get('error'):
                            error_msg = f"Failed to create match for sample app {sample_app.sample_application_id} and product {campaign_product.product_id}: {match_result['error']}"
                            logger.error(f"❌ {error_msg}")
                            errors.append(error_msg)
                            continue

                        if match_result['created']:
                            matches_created += 1
                            logger.info(f"✅ Created new match: {sample_app.creator} - {campaign_product.name[:50]}")
                        elif match_result['updated']:
                            matches_updated += 1
                            logger.info(f"🔄 Updated existing match: {sample_app.creator} - {campaign_product.name[:50]}")

                        matches_found += 1

                    # Check if we should generate an affiliate link (outside the transaction)
                    if match_result.get('match'):
                        try:
                            self._check_and_generate_affiliate_link(match_result['match'])
                        except Exception as affiliate_error:
                            logger.error(f"❌ Failed to generate affiliate link for match {match_result['match'].id}: {str(affiliate_error)}")
                            # Don't add to errors - the match was still created successfully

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
            "errors": errors,
            "scope": scope_description
        }

        logger.info(f"🎉 Sample product matching completed ({scope_description}): {result}")
        return result

    def cleanup_duplicate_matches(self) -> Dict[str, Any]:
        """
        Clean up duplicate SampleProductMatch records, keeping only the one with highest commission rate.

        Returns:
            Dict with cleanup statistics
        """
        logger.info("🧹 Starting cleanup of duplicate sample product matches")

        from django.db.models import Count

        # Find products that have multiple matches for the same creator
        duplicates_query = SampleProductMatch.objects.values(
            'creator', 'product_id'
        ).annotate(
            count=Count('id')
        ).filter(count__gt=1)

        duplicates = list(duplicates_query)

        if not duplicates:
            logger.info("✅ No duplicate matches found")
            return {
                "duplicate_groups": 0,
                "records_removed": 0,
                "records_kept": 0,
                "errors": []
            }

        logger.info(f"🔍 Found {len(duplicates)} groups of duplicate matches")

        records_removed = 0
        records_kept = 0
        errors = []

        with transaction.atomic():
            for duplicate_group in duplicates:
                try:
                    creator = duplicate_group['creator']
                    product_id = duplicate_group['product_id']
                    count = duplicate_group['count']

                    logger.info(f"🔄 Processing {count} duplicates for {creator} - product {product_id}")

                    # Get all matches for this creator/product combination
                    matches = SampleProductMatch.objects.filter(
                        creator=creator,
                        product_id=product_id
                    ).order_by('-campaign_total_commission_rate', '-created_at')

                    # Keep the first one (highest commission rate, most recent)
                    best_match = matches.first()
                    records_kept += 1

                    # Remove the rest
                    duplicates_to_remove = matches.exclude(id=best_match.id)
                    removed_count = duplicates_to_remove.count()
                    duplicates_to_remove.delete()

                    records_removed += removed_count
                    logger.info(f"✅ Kept match with {best_match.campaign_total_commission_rate/100:.2f}% commission, removed {removed_count} duplicates")

                except Exception as e:
                    error_msg = f"Failed to cleanup duplicates for {duplicate_group}: {str(e)}"
                    logger.error(f"❌ {error_msg}")
                    errors.append(error_msg)

        result = {
            "duplicate_groups": len(duplicates),
            "records_removed": records_removed,
            "records_kept": records_kept,
            "errors": errors
        }

        logger.info(f"🎉 Duplicate cleanup completed: {result}")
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
        # logger.debug(f"🔍 Extracted creator: '{creator_value}' (type: {type(creator_value)})")
        # logger.debug(f"🔍 Extracted discord_id: '{discord_id_value}' (type: {type(discord_id_value)})")


        
        # Use update_or_create to handle duplicates
        try:
            # Validate all required fields before attempting database operation
            validation_errors = []

            if not sample_app.sample_application_id:
                validation_errors.append("Sample application ID is required")
            if not campaign_product.product_id:
                validation_errors.append("Campaign product ID is required")
            if not creator_value:
                validation_errors.append("Creator value is required")
            if not discord_id_value:
                validation_errors.append("Discord ID value is required")
            if not campaign_product.campaign_id:
                validation_errors.append("Campaign ID is required")
            if not campaign_product.name:
                validation_errors.append("Product name is required")
            if not campaign_product.shop_name:
                validation_errors.append("Shop name is required")
            if not campaign_product.review_status:
                validation_errors.append("Review status is required")

            if validation_errors:
                error_msg = f"Validation failed: {'; '.join(validation_errors)}"
                logger.error(f"❌ {error_msg}")
                return {
                    'created': False,
                    'updated': False,
                    'match': None,
                    'error': error_msg
                }

            # Ensure all string fields are properly converted and not None
            safe_match_data = {
                'creator': str(creator_value)[:200],  # Truncate to max length
                'discord_id': str(discord_id_value)[:100],
                'sample_application_id': str(sample_app.sample_application_id)[:100],
                'sample_product_id': str(sample_app.sample_product_id)[:100] if sample_app.sample_product_id else '',
                'campaign_id': str(campaign_product.campaign_id)[:100],
                'product_id': str(campaign_product.product_id)[:100],
                'product_name': str(campaign_product.name)[:1000],
                'shop_name': str(campaign_product.shop_name)[:200],
                'review_status': str(campaign_product.review_status)[:50],
                # Optional fields (can be None)
                'sample_commission_rate': sample_app.commission_rate,
                'sample_commission_rate_percentage': commission_percentage,
                # ✅ FIXED: Use calculated_commission_rate instead of total_commission_rate
                'campaign_total_commission_rate': campaign_product.calculated_commission_rate or campaign_product.total_commission_rate,
                'campaign_creator_commission_rate': campaign_product.creator_commission_rate,
                'campaign_partner_commission_rate': campaign_product.partner_commission_rate,
                'campaign_open_collaboration_commission_rate': campaign_product.open_collaboration_commission_rate,
                'category_id': str(campaign_product.category_id)[:100] if campaign_product.category_id else None,
                'category_name': str(campaign_product.category_name)[:200] if campaign_product.category_name else None,
                'is_available': bool(campaign_product.is_available) if campaign_product.is_available is not None else True,
                'lowest_price_amount': str(campaign_product.lowest_price_amount)[:50] if campaign_product.lowest_price_amount else None,
                'lowest_price_currency': str(campaign_product.lowest_price_currency)[:10] if campaign_product.lowest_price_currency else None,
                'lowest_price_formatted': campaign_product.lowest_price_formatted,  # Copy formatted price from campaign product
                'highest_price_amount': str(campaign_product.highest_price_amount)[:50] if campaign_product.highest_price_amount else None,
                'highest_price_currency': str(campaign_product.highest_price_currency)[:10] if campaign_product.highest_price_currency else None,
                'inventory': campaign_product.inventory,
                'product_sales': campaign_product.product_sales,
                'sample_quota': campaign_product.sample_quota,
                'match_status': 'ACTIVE',
                'last_synced_at': timezone.now(),
                'sample_application_record': sample_app,
                'campaign_product_record': campaign_product,
                # ✅ PRESERVE ORIGINAL DATE: Use sample application's detected_at date
                'created_at': sample_app.detected_at,
                'updated_at': timezone.now(),
            }

            # ✅ FIX: Handle created_at preservation manually since auto_now_add=True ignores defaults
            try:
                # Try to get existing match
                match = SampleProductMatch.objects.get(
                    sample_application_id=str(sample_app.sample_application_id),
                    product_id=str(campaign_product.product_id)
                )
                # Update existing match (don't change created_at)
                for key, value in safe_match_data.items():
                    if key not in ['created_at']:  # Skip created_at for updates
                        setattr(match, key, value)
                match.save()
                created = False

            except SampleProductMatch.DoesNotExist:
                # Create new match with explicit created_at
                safe_match_data_copy = safe_match_data.copy()
                created_at_value = safe_match_data_copy.pop('created_at')

                # Remove fields that are already being passed as explicit arguments
                safe_match_data_copy.pop('sample_application_id', None)
                safe_match_data_copy.pop('product_id', None)

                match = SampleProductMatch(
                    sample_application_id=str(sample_app.sample_application_id),
                    product_id=str(campaign_product.product_id),
                    **safe_match_data_copy
                )
                # Override the auto_now_add field manually
                match.created_at = created_at_value
                match.save()
                created = True

            logger.debug(f"{'✅ Created' if created else '🔄 Updated'} match: {creator_value} - {campaign_product.name[:30]}")

        except Exception as create_error:
            logger.error(f"❌ Failed to create/update SampleProductMatch:")
            logger.error(f"   Sample App ID: {sample_app.sample_application_id}")
            logger.error(f"   Product ID: {campaign_product.product_id}")
            logger.error(f"   Creator value: '{creator_value}' (type: {type(creator_value)})")
            logger.error(f"   Discord ID value: '{discord_id_value}' (type: {type(discord_id_value)})")
            logger.error(f"   Campaign ID: {campaign_product.campaign_id}")
            logger.error(f"   Product name: {campaign_product.name}")
            logger.error(f"   Shop name: {campaign_product.shop_name}")
            logger.error(f"   Review status: {campaign_product.review_status}")
            logger.error(f"   Error: {str(create_error)}")

            # Don't re-raise the error - log it and continue with other matches
            return {
                'created': False,
                'updated': False,
                'match': None,
                'error': str(create_error)
            }
        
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

    def _check_and_generate_affiliate_link(self, match: 'SampleProductMatch') -> None:
        """
        Check if campaign commission is higher than sample commission and generate affiliate link.

        Args:
            match: The SampleProductMatch to check
        """
        try:
            # Check if both commission rates are available
            if not match.sample_commission_rate or not match.campaign_total_commission_rate:
                logger.debug(f"🔍 Skipping affiliate link check for {match.creator} - missing commission rates")
                return

            # Check if campaign commission is higher than sample commission
            if match.campaign_total_commission_rate <= match.sample_commission_rate:
                logger.debug(f"🔍 Campaign commission ({match.campaign_total_commission_rate/100:.2f}%) not higher than sample commission ({match.sample_commission_rate/100:.2f}%) for {match.creator}")
                return

            # Check if affiliate link already exists
            from tiktok.models import AffiliateLink
            existing_link = AffiliateLink.objects.filter(
                product_id=match.product_id,
                creator=match.creator,
                campaign_id=match.campaign_id
            ).first()

            if existing_link:
                logger.debug(f"🔗 Affiliate link already exists for {match.creator} - {match.product_id}")
                return

            logger.info(f"🎯 Campaign commission ({match.campaign_total_commission_rate/100:.2f}%) is higher than sample commission ({match.sample_commission_rate/100:.2f}%) for {match.creator}")
            logger.info(f"🔗 Generating affiliate link with higher commission rate...")

            # Generate affiliate link using the higher campaign commission rate
            from integration.tiktok import PartnerAPI
            from tiktok.services.affiliate_links import AffiliateLinkService

            partner_api = PartnerAPI()
            affiliate_service = AffiliateLinkService()

            # Generate the affiliate link
            link_result = partner_api.generate_affiliate_link(
                campaign_id=match.campaign_id,
                product_id=match.product_id,
                creator_commission_rate=match.campaign_total_commission_rate
            )

            # Create AffiliateLink record
            affiliate_link = affiliate_service._create_affiliate_link_record(
                match,
                link_result,
                match.campaign_total_commission_rate
            )

            improvement = match.campaign_total_commission_rate - match.sample_commission_rate
            logger.info(f"✅ Generated affiliate link for {match.creator}: +{improvement/100:.2f}% better commission")
            logger.info(f"🔗 Link: {affiliate_link.affiliate_link[:50]}...")

            # Automatically replace showcase product with better commission version
            self._replace_showcase_product_with_affiliate_link(match, affiliate_link)

        except Exception as link_error:
            logger.error(f"❌ Failed to generate affiliate link for {match.creator} - {match.product_id}: {str(link_error)}")
            # Don't raise the error - we don't want to fail the entire matching process

    def _replace_showcase_product_with_affiliate_link(self, match: 'SampleProductMatch', affiliate_link: 'AffiliateLink') -> None:
        """
        Replace a showcase product with an affiliate link and create a ShowcaseUpdate record.

        Args:
            match: The SampleProductMatch that triggered the replacement
            affiliate_link: The AffiliateLink to use for replacement
        """
        from tiktok.models import ShowcaseUpdate
        from integration.tiktok import TikTokCreatorAPI
        from django.utils import timezone

        # Calculate commission improvement
        old_commission = match.sample_commission_rate or 0
        new_commission = affiliate_link.used_commission_rate
        commission_improvement = new_commission - old_commission

        # Get main image from ShowcaseProduct if available
        main_image = ''
        try:
            from tiktok.models import ShowcaseProduct
            showcase_product = ShowcaseProduct.objects.filter(
                discord_id=match.discord_id,
                product_id=match.product_id
            ).first()
            if showcase_product and showcase_product.main_image:
                main_image = showcase_product.main_image
                logger.debug(f"🖼️ Found main image for product {match.product_id}: {main_image[:50]}...")
        except Exception as img_error:
            logger.warning(f"⚠️ Could not fetch main image for product {match.product_id}: {img_error}")

        # Create ShowcaseUpdate record
        showcase_update = ShowcaseUpdate.objects.create(
            creator=match.creator,
            discord_id=match.discord_id,
            product_id=match.product_id,
            product_name=match.product_name,
            shop_name=match.shop_name,
            old_commission_rate=old_commission,
            new_commission_rate=new_commission,
            commission_improvement=commission_improvement,
            affiliate_link=affiliate_link.affiliate_link,
            link_id=affiliate_link.link_id,
            main_image=main_image,
            # ✅ FIX: Add lowest_price_formatted for GMV calculations
            lowest_price_formatted=match.lowest_price_formatted,
            replacement_status='IN_PROGRESS',
            replacement_method='AUTOMATIC',
            affiliate_link_record=affiliate_link,
            sample_product_match=match
        )

        logger.info(f"🔄 Starting showcase replacement for {match.creator}: {old_commission/100:.2f}% → {new_commission/100:.2f}% (+{commission_improvement/100:.2f}%)")

        try:
            from integration.tiktok import CreatorAPI
            creator_api = CreatorAPI()

            # Set the user for authentication
            creator_api._set_user_from_discord_id(match.discord_id)

            # Step 1: Remove the old product from showcase
            logger.info(f"🗑️ Removing product {match.product_id} from showcase for {match.creator} (Discord: {match.discord_id})")

            try:
                remove_result = creator_api.remove_the_showcase_product(
                    discord_id=match.discord_id,
                    product_ids=[match.product_id]
                )
                logger.info(f"🗑️ Remove API call completed. Result type: {type(remove_result)}")
                logger.info(f"🗑️ Remove result: {remove_result}")

                # Update showcase update record - TikTok API uses code=0 for success
                if isinstance(remove_result, dict):
                    remove_code = remove_result.get('code')
                    showcase_update.remove_api_success = remove_code == 0
                    showcase_update.remove_api_response = remove_result
                    logger.info(f"🗑️ Remove API code: {remove_code}, success: {remove_code == 0}")
                else:
                    showcase_update.remove_api_success = bool(remove_result)
                    showcase_update.remove_api_response = {'result': str(remove_result), 'type': str(type(remove_result))}
                    logger.warning(f"🗑️ Remove API returned non-dict: {remove_result}")

            except Exception as remove_error:
                logger.error(f"❌ Remove API call failed: {str(remove_error)}")
                showcase_update.remove_api_success = False
                showcase_update.remove_api_response = {
                    'error': str(remove_error),
                    'error_type': type(remove_error).__name__
                }

            showcase_update.save()

            # Step 2: Add the product back with new affiliate link
            logger.info(f"➕ Adding product {match.product_id} back to showcase with affiliate link")
            logger.info(f"➕ Affiliate link: {affiliate_link.affiliate_link[:100]}...")

            try:
                # Match the working handler pattern - pass affiliate link as first parameter
                add_result = creator_api.add_product_to_showcase(
                    affiliate_link.affiliate_link,  # Pass as first positional parameter (data)
                    match.discord_id  # Pass discord_id as second parameter
                )
                logger.info(f"➕ Add API call completed. Result type: {type(add_result)}")
                logger.info(f"➕ Add result: {add_result}")

                # Update showcase update record - TikTok API uses code=0 for success
                if isinstance(add_result, dict):
                    add_code = add_result.get('code')
                    showcase_update.add_api_success = add_code == 0
                    showcase_update.add_api_response = add_result
                    logger.info(f"➕ Add API code: {add_code}, success: {add_code == 0}")
                else:
                    showcase_update.add_api_success = bool(add_result)
                    showcase_update.add_api_response = {'result': str(add_result), 'type': str(type(add_result))}
                    logger.warning(f"➕ Add API returned non-dict: {add_result}")

            except Exception as add_error:
                logger.error(f"❌ Add API call failed: {str(add_error)}")
                showcase_update.add_api_success = False
                showcase_update.add_api_response = {
                    'error': str(add_error),
                    'error_type': type(add_error).__name__
                }

            showcase_update.save()

            # Mark as completed if both operations succeeded
            if showcase_update.remove_api_success and showcase_update.add_api_success:
                showcase_update.mark_as_completed()

                # Update the affiliate link record to mark it as used in showcase
                affiliate_link.used_in_showcase = True
                affiliate_link.showcase_updated_at = timezone.now()
                affiliate_link.save()

                logger.info(f"🎉 Successfully replaced showcase product with {new_commission/100:.2f}% commission")
                logger.info(f"📝 ShowcaseUpdate record created: ID {showcase_update.id}")

                # Send Discord DM notification to creator for successful replacement
                try:
                    import time
                    from services.discord_notifications import DiscordNotificationService
                    discord_service = DiscordNotificationService()

                    # Create personalized embed for the creator
                    embed = {
                        "title": f"🎉 Showcase Updated!",
                        "description": f"**{showcase_update.product_name}** • {showcase_update.shop_name}\n📊 **{showcase_update.old_commission_rate/100:.2f}%** → **{showcase_update.new_commission_rate/100:.2f}%** (+{showcase_update.commission_improvement/100:.2f}%)",
                        "color": 0x00ff00,  # Green for success
                        "fields": [
                            {
                                "name": "🕐 Updated",
                                "value": f"<t:{int(showcase_update.replacement_completed_at.timestamp())}:R>",
                                "inline": True
                            }
                        ]
                    }

                    # Add product image if available
                    if showcase_update.main_image:
                        embed["thumbnail"] = {"url": showcase_update.main_image}

                    # Send DM to the creator with logging context
                    notification_sent = discord_service.send_dm_to_user(
                        discord_id=showcase_update.discord_id,
                        embed=embed,
                        creator=showcase_update.creator,
                        showcase_update=showcase_update,
                        triggered_by='sample_product_matching',
                        batch_id=None  # Will be set by the caller if batched
                    )

                    if notification_sent:
                        logger.info(f"📢 Discord DM sent to creator {showcase_update.creator} for showcase update ID {showcase_update.id}")
                        # Add delay after successful DM to prevent rate limiting
                        time.sleep(3)  # 3 second delay between DMs
                    else:
                        logger.warning(f"⚠️ Failed to send Discord DM to creator {showcase_update.creator} for showcase update ID {showcase_update.id}")
                        # Shorter delay for queued/failed DMs
                        time.sleep(1)

                except Exception as discord_error:
                    logger.error(f"❌ Error sending Discord DM notification: {discord_error}")
                    # Don't fail the whole operation if Discord notification fails

            else:
                showcase_update.mark_as_failed("One or both API operations failed")
                logger.error(f"❌ Showcase replacement failed - API operations unsuccessful")

        except Exception as showcase_error:
            error_msg = f"Failed to replace showcase product: {str(showcase_error)}"
            showcase_update.mark_as_failed(error_msg)
            logger.error(f"❌ {error_msg}")
            # Don't raise - affiliate link was still created successfully

    def test_showcase_replacement_with_existing_data(self):
        """
        Test method to trigger showcase replacement with existing failed data.
        This will use the enhanced logging to show what's happening.
        """
        from tiktok.models import ShowcaseUpdate, AffiliateLink

        logger.info("🧪 Testing showcase replacement with existing data...")

        # Get a failed showcase update to retry
        failed_update = ShowcaseUpdate.objects.filter(
            replacement_status='FAILED'
        ).first()

        if not failed_update:
            logger.info("❌ No failed showcase updates found to test with")
            return

        if not failed_update.affiliate_link_record:
            logger.info("❌ No affiliate link record found for failed update")
            return

        # Get the related match and affiliate link
        affiliate_link = failed_update.affiliate_link_record
        sample_match = failed_update.sample_product_match

        if not sample_match:
            logger.info("❌ No sample product match found for failed update")
            return

        logger.info(f"🔄 Retesting showcase replacement for:")
        logger.info(f"   Creator: {failed_update.creator}")
        logger.info(f"   Product: {failed_update.product_name[:50]}...")
        logger.info(f"   Commission: {failed_update.old_commission_percentage} → {failed_update.new_commission_percentage}")

        # Call the showcase replacement method with enhanced logging
        self._replace_showcase_product_with_affiliate_link(sample_match, affiliate_link)

    def _replace_showcase_product_simple(self, match: 'SampleProductMatch', affiliate_link: 'AffiliateLink') -> None:
        """
        Simple showcase product replacement without ShowcaseUpdate tracking.
        Used temporarily until ShowcaseUpdate table is created.
        """
        from integration.tiktok import TikTokCreatorAPI
        from django.utils import timezone

        old_commission = match.sample_commission_rate or 0
        new_commission = affiliate_link.used_commission_rate
        commission_improvement = new_commission - old_commission

        logger.info(f"🔄 Starting simple showcase replacement for {match.creator}: {old_commission/100:.2f}% → {new_commission/100:.2f}% (+{commission_improvement/100:.2f}%)")

        try:
            from integration.tiktok import CreatorAPI
            creator_api = CreatorAPI()

            # Set the user for authentication
            creator_api._set_user_from_discord_id(match.discord_id)

            # Step 1: Remove the old product from showcase
            logger.info(f"🗑️ Removing product {match.product_id} from showcase")
            remove_result = creator_api.remove_the_showcase_product(
                discord_id=match.discord_id,
                product_ids=[match.product_id]
            )
            logger.info(f"🗑️ Remove result: {remove_result}")

            # Step 2: Add the product back with new affiliate link
            logger.info(f"➕ Adding product {match.product_id} back to showcase with affiliate link")
            add_result = creator_api.add_product_to_showcase(
                affiliate_link.affiliate_link,  # Pass as first positional parameter
                match.discord_id  # Pass discord_id as second parameter
            )
            logger.info(f"➕ Add result: {add_result}")

            # Update the affiliate link record to mark it as used in showcase
            affiliate_link.used_in_showcase = True
            affiliate_link.showcase_updated_at = timezone.now()
            affiliate_link.save()

            logger.info(f"🎉 Successfully replaced showcase product with {new_commission/100:.2f}% commission")
            logger.info(f"📝 AffiliateLink updated: used_in_showcase=True")

        except Exception as showcase_error:
            logger.error(f"❌ Failed to replace showcase product: {str(showcase_error)}")
            # Don't raise - affiliate link was still created successfully
