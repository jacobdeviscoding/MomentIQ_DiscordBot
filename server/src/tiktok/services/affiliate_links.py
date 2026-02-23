from typing import List, Dict, Any, Optional
from django.db import transaction, models
from django.utils import timezone
from core.logger import logger
from tiktok.models import SampleProductMatch, AffiliateLink
from integration.tiktok import CreatorAPI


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

        # ✅ FIXED: Find matches where calculated commission is higher than sample commission
        # Note: campaign_total_commission_rate now contains the calculated commission rate
        # Also exclude matches that already have an AffiliateLink record by checking the table directly
        existing_link_keys = set(
            AffiliateLink.objects.values_list('product_id', 'creator', 'campaign_id')
        )
        logger.info(f"📊 Found {len(existing_link_keys)} existing affiliate links")

        matches_query = SampleProductMatch.objects.filter(
            sample_commission_rate__isnull=False,
            campaign_total_commission_rate__isnull=False,
            campaign_total_commission_rate__gt=models.F('sample_commission_rate'),
            match_status='ACTIVE'
        )

        if limit:
            matches_query = matches_query[:limit]
            logger.info(f"📊 Limited to {limit} matches for processing")

        # Filter out matches that already have affiliate links
        matches = [
            m for m in matches_query
            if (m.product_id, m.creator, m.campaign_id) not in existing_link_keys
        ]

        if not matches:
            logger.warning("⚠️ No matches found with better campaign commissions (or all already have links)")
            return {
                "total_matches": 0,
                "links_generated": 0,
                "links_failed": 0,
                "links_skipped_duplicate": 0,
                "links_skipped_unavailable": 0,
                "errors": []
            }

        # Pre-filter: Check which campaign products are still available
        from tiktok.models import CampaignProduct, Campaign

        # Get unavailable product+campaign combinations
        unavailable_products = set(
            CampaignProduct.objects.filter(
                models.Q(is_available=False) | models.Q(review_status='REJECTED')
            ).values_list('product_id', 'campaign_id')
        )

        # Get CLOSED campaigns
        closed_campaigns = set(
            Campaign.objects.filter(status='CLOSED').values_list('campaign_id', flat=True)
        )

        # Filter matches to only process available products in non-closed campaigns
        original_count = len(matches)
        matches = [
            m for m in matches
            if (m.product_id, m.campaign_id) not in unavailable_products
            and m.campaign_id not in closed_campaigns
        ]
        unavailable_count = original_count - len(matches)

        if unavailable_count > 0:
            logger.info(f"⏭️ Skipping {unavailable_count} matches with unavailable products or closed campaigns")

        logger.info(f"📋 Processing {len(matches)} matches with better campaign commissions")

        links_generated = 0
        links_failed = 0
        links_skipped = 0
        links_skipped_unavailable = unavailable_count
        links_reused_from_campaign = 0  # 🚀 Track links reused from CampaignProduct
        errors = []

        # Import here to avoid circular imports
        from integration.tiktok import PartnerAPI

        partner_api = PartnerAPI()

        # Process each match in its own transaction to avoid one failure breaking all
        for i, match in enumerate(matches, 1):
            try:
                logger.info(f"🔗 Processing match {i}/{len(matches)}: {match.creator} - {match.product_name[:50]}")
                logger.info(f"💰 Sample rate: {match.sample_commission_rate/100:.2f}%, Calculated rate: {match.campaign_total_commission_rate/100:.2f}%")

                # Double-check if affiliate link already exists (in case of race condition)
                existing_link = AffiliateLink.objects.filter(
                    product_id=match.product_id,
                    creator=match.creator,
                    campaign_id=match.campaign_id
                ).first()

                if existing_link:
                    logger.info(f"⏭️ Skipping - affiliate link already exists for {match.creator} - {match.product_id}")
                    links_skipped += 1
                    continue

                # ✅ FIXED: Use the calculated commission rate (stored in campaign_total_commission_rate)
                commission_rate_to_use = match.campaign_total_commission_rate

                # Validate commission rate against campaign product's max rate
                campaign_product = CampaignProduct.objects.filter(
                    product_id=match.product_id,
                    campaign_id=match.campaign_id
                ).first()

                if campaign_product and campaign_product.total_commission_rate:
                    max_rate = campaign_product.total_commission_rate
                    if commission_rate_to_use > max_rate:
                        logger.warning(f"⚠️ Capping commission rate from {commission_rate_to_use/100:.2f}% to max {max_rate/100:.2f}%")
                        commission_rate_to_use = max_rate

                # Ensure minimum commission rate (TikTok requires at least 100 = 1%)
                if commission_rate_to_use < 100:
                    logger.warning(f"⚠️ Commission rate {commission_rate_to_use} is below minimum, setting to 100")
                    commission_rate_to_use = 100

                # 🚀 OPTIMIZATION: Check if CampaignProduct already has an affiliate link
                # This skips API calls for products that already have links
                existing_campaign_link = None
                if campaign_product and campaign_product.affiliate_link:
                    existing_campaign_link = campaign_product.affiliate_link
                    logger.info(f"📦 Found existing affiliate link in CampaignProduct for {match.product_id}")

                if existing_campaign_link:
                    # Use existing affiliate link from CampaignProduct (no API call needed!)
                    link_result = {
                        "affiliate_link": existing_campaign_link,
                        "link_id": f"campaign_product_{campaign_product.id}"
                    }
                    links_reused_from_campaign += 1
                    logger.info(f"✅ Using existing CampaignProduct affiliate link (skipped API call)")
                else:
                    # Generate the affiliate link via API
                    link_result = partner_api.generate_affiliate_link(
                        campaign_id=match.campaign_id,
                        product_id=match.product_id,
                        creator_commission_rate=commission_rate_to_use
                    )
                    logger.info(f"🔗 Generated new affiliate link via TikTok API")

                    # 🚀 Save the generated link to CampaignProduct for future reuse
                    if campaign_product and link_result.get("affiliate_link"):
                        campaign_product.affiliate_link = link_result["affiliate_link"]
                        campaign_product.affiliate_link_generated_at = timezone.now()
                        campaign_product.affiliate_link_error = None  # Clear any previous error
                        campaign_product.save(update_fields=[
                            'affiliate_link',
                            'affiliate_link_generated_at',
                            'affiliate_link_error'
                        ])
                        logger.info(f"💾 Saved affiliate link to CampaignProduct {campaign_product.id}")

                # Create AffiliateLink record in its own transaction
                with transaction.atomic():
                    affiliate_link = self._create_affiliate_link_record(match, link_result, commission_rate_to_use)

                links_generated += 1
                logger.info(f"✅ Created AffiliateLink for {match.creator}: {affiliate_link.affiliate_link[:50]}...")

            except Exception as link_error:
                error_msg = f"Failed to generate link for {match.creator} - {match.product_id}: {str(link_error)}"
                logger.error(f"❌ {error_msg}")
                errors.append(error_msg)
                links_failed += 1

        result = {
            "total_matches": len(matches),
            "links_generated": links_generated,
            "links_reused_from_campaign": links_reused_from_campaign,  # 🚀 How many skipped API calls
            "links_failed": links_failed,
            "links_skipped_duplicate": links_skipped,
            "links_skipped_unavailable": links_skipped_unavailable,
            "errors": errors
        }

        # NOTE: Showcase product replacement is now handled by a separate scheduled task
        # This separation ensures TikTok API has time to process between operations:
        # 1. match_sample_products (02:00) - Creates SampleProductMatch records
        # 2. generate_affiliate_links (02:30) - Generates affiliate links (THIS METHOD)
        # 3. replace_showcase_products (03:00) - Removes old + adds new products to showcase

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
            # ✅ FIXED: Store the calculated commission rate in campaign_commission_rate field
            campaign_commission_rate=match.campaign_total_commission_rate,
            # ✅ FIXED: used_commission_rate now uses the calculated commission rate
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
            raw_api_response=link_result.get("raw_response", {}),
            # Showcase tracking fields
            used_in_showcase=False,  # Will be set to True when used in showcase replacement
            showcase_updated_at=None  # Will be set when showcase is updated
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

    def replace_showcase_products_with_better_commissions(self, limit: Optional[int] = None) -> Dict[str, Any]:
        """
        Replace showcase products with higher commission versions after generating affiliate links.

        This method:
        1. Validates creator tokens before processing
        2. Finds affiliate links with better commission rates
        3. Removes the old product from showcase
        4. Adds the same product back with new affiliate link and higher commission
        5. Creates ShowcaseUpdate records for tracking

        Args:
            limit: Optional limit on number of products to process

        Returns:
            Dict with replacement statistics
        """
        logger.info("🔄 Starting showcase product replacement with better commissions")

        start_time = timezone.now()
        total_processed = 0
        products_replaced = 0
        skipped_invalid_token = 0
        errors = []

        try:
            from tiktok.models import TTCreator, ShowcaseUpdate, ShowcaseProduct

            # Step 1: Pre-validate creator tokens
            valid_discord_ids = set()
            invalid_discord_ids = set()

            creators = TTCreator.objects.select_related('discord_id').all()
            for creator in creators:
                discord_id = creator.discord_id.discord_id if creator.discord_id else None
                if not discord_id:
                    continue

                # Check if token is valid (field is access_expiry_time)
                if not creator.access_token:
                    invalid_discord_ids.add(discord_id)
                elif creator.access_expiry_time and creator.access_expiry_time < timezone.now():
                    invalid_discord_ids.add(discord_id)
                else:
                    valid_discord_ids.add(discord_id)

            logger.info(f"🔐 Valid tokens: {len(valid_discord_ids)}, Invalid tokens: {len(invalid_discord_ids)}")

            # Step 2: Find affiliate links that have better commission rates
            affiliate_links_query = AffiliateLink.objects.filter(
                sample_product_match__isnull=False,
                sample_product_match__sample_commission_rate__isnull=False,
                used_commission_rate__gt=models.F('sample_product_match__sample_commission_rate'),
                used_in_showcase=False  # Only process links not yet used in showcase
            ).select_related('sample_product_match')

            if limit:
                affiliate_links_query = affiliate_links_query[:limit]

            affiliate_links = list(affiliate_links_query)
            logger.info(f"📊 Found {len(affiliate_links)} affiliate links with better commissions")

            for affiliate_link in affiliate_links:
                total_processed += 1

                try:
                    match = affiliate_link.sample_product_match
                    discord_id = match.discord_id
                    product_id = match.product_id

                    # Skip if creator has invalid token
                    if discord_id in invalid_discord_ids:
                        skipped_invalid_token += 1
                        logger.debug(f"⏭️ Skipping {match.creator} - invalid/expired token")
                        continue

                    # Calculate commission values
                    old_commission = match.sample_commission_rate or 0
                    new_commission = affiliate_link.used_commission_rate
                    commission_improvement = new_commission - old_commission

                    logger.info(f"🔄 Processing {match.creator}: {product_id}")
                    logger.info(f"💰 Commission: {old_commission/100:.2f}% → {new_commission/100:.2f}% (+{commission_improvement/100:.2f}%)")

                    # Get main image from ShowcaseProduct if available
                    main_image = ''  # Default to empty string (NOT None - field is NOT NULL)
                    try:
                        showcase_product = ShowcaseProduct.objects.filter(
                            discord_id=discord_id, product_id=product_id
                        ).first()
                        if showcase_product and showcase_product.main_image:
                            main_image = showcase_product.main_image
                    except Exception:
                        pass

                    # Create ShowcaseUpdate record
                    showcase_update = ShowcaseUpdate.objects.create(
                        creator=match.creator,
                        discord_id=discord_id,
                        product_id=product_id,
                        product_name=match.product_name,
                        shop_name=match.shop_name,
                        old_commission_rate=old_commission,
                        new_commission_rate=new_commission,
                        commission_improvement=commission_improvement,
                        affiliate_link=affiliate_link.affiliate_link,
                        link_id=affiliate_link.link_id,
                        main_image=main_image,  # Empty string if not found (field is NOT NULL)
                        lowest_price_formatted=match.lowest_price_formatted,
                        replacement_status='IN_PROGRESS',
                        replacement_method='AUTOMATIC',
                        affiliate_link_record=affiliate_link,
                        sample_product_match=match
                    )

                    # Initialize TikTok Creator API
                    creator_api = CreatorAPI()
                    creator_api._set_user_from_discord_id(discord_id)

                    # Step 1: Remove the old product from showcase
                    try:
                        remove_result = creator_api.remove_the_showcase_product(
                            discord_id=discord_id,
                            product_ids=[product_id]
                        )
                        if isinstance(remove_result, dict):
                            showcase_update.remove_api_success = remove_result.get('code') == 0
                            showcase_update.remove_api_response = remove_result
                        else:
                            showcase_update.remove_api_success = bool(remove_result)
                        logger.info(f"🗑️ Remove: {'✅' if showcase_update.remove_api_success else '❌'}")
                    except Exception as remove_error:
                        showcase_update.remove_api_success = False
                        showcase_update.remove_api_response = {'error': str(remove_error)}
                        logger.error(f"🗑️ Remove failed: {remove_error}")

                    showcase_update.save()

                    # Step 2: Add the product back with new affiliate link
                    try:
                        add_result = creator_api.add_product_to_showcase(
                            affiliate_link.affiliate_link,
                            discord_id
                        )
                        if isinstance(add_result, dict):
                            # New format: {"success": [...], "failed": [...], "total": N}
                            if 'success' in add_result:
                                showcase_update.add_api_success = len(add_result.get('success', [])) > 0
                            else:
                                # Old format with 'code'
                                showcase_update.add_api_success = add_result.get('code') == 0
                            showcase_update.add_api_response = add_result
                        else:
                            showcase_update.add_api_success = bool(add_result)
                        logger.info(f"➕ Add: {'✅' if showcase_update.add_api_success else '❌'}")
                    except Exception as add_error:
                        showcase_update.add_api_success = False
                        showcase_update.add_api_response = {'error': str(add_error)}
                        logger.error(f"➕ Add failed: {add_error}")

                    # Update ShowcaseUpdate status
                    if showcase_update.remove_api_success and showcase_update.add_api_success:
                        showcase_update.replacement_status = 'COMPLETED'
                        showcase_update.replacement_completed_at = timezone.now()
                        products_replaced += 1
                        logger.info(f"🎉 Successfully replaced product {product_id}")
                    else:
                        showcase_update.replacement_status = 'FAILED'
                        showcase_update.error_message = f"Remove: {showcase_update.remove_api_success}, Add: {showcase_update.add_api_success}"

                    showcase_update.save()

                    # Mark affiliate link as used
                    affiliate_link.used_in_showcase = True
                    affiliate_link.showcase_updated_at = timezone.now()
                    affiliate_link.save()

                except Exception as e:
                    error_msg = f"Failed to replace product {affiliate_link.product_id}: {str(e)}"
                    logger.error(f"❌ {error_msg}")
                    errors.append(error_msg)
                    continue

        except Exception as e:
            error_msg = f"Error in showcase replacement process: {str(e)}"
            logger.error(f"❌ {error_msg}")
            errors.append(error_msg)

        processing_time = (timezone.now() - start_time).total_seconds()

        logger.info(f"🏁 Showcase replacement completed:")
        logger.info(f"   📊 Total processed: {total_processed}")
        logger.info(f"   🔄 Products replaced: {products_replaced}")
        logger.info(f"   ⏭️ Skipped (invalid token): {skipped_invalid_token}")
        logger.info(f"   ❌ Errors: {len(errors)}")
        logger.info(f"   ⏱️ Processing time: {processing_time:.2f}s")

        # Send Discord summary notification if products were replaced
        if products_replaced > 0:
            try:
                from services.discord_notifications import DiscordNotificationService

                # Get recent ShowcaseUpdate records for this batch
                recent_updates = ShowcaseUpdate.objects.filter(
                    replacement_completed_at__gte=start_time,
                    replacement_status='COMPLETED'
                ).order_by('-replacement_completed_at')

                if recent_updates.exists():
                    discord_service = DiscordNotificationService()
                    notification_sent = discord_service.send_bulk_update_summary(
                        list(recent_updates),
                        total_processed
                    )

                    if notification_sent:
                        logger.info(f"📢 Discord bulk summary sent for {products_replaced} replacements")
                    else:
                        logger.warning(f"⚠️ Failed to send Discord bulk summary")

            except Exception as discord_error:
                logger.error(f"❌ Error sending Discord bulk summary: {discord_error}")
                # Don't fail the whole operation if Discord notification fails

        return {
            'total_processed': total_processed,
            'products_replaced': products_replaced,
            'skipped_invalid_token': skipped_invalid_token,
            'errors': errors,
            'processing_time': f"{processing_time:.2f}s"
        }

    def cleanup_duplicate_affiliate_links(self) -> Dict[str, Any]:
        """
        Clean up duplicate AffiliateLink records, keeping only the one with highest commission rate.

        Returns:
            Dict with cleanup statistics
        """
        logger.info("🧹 Starting cleanup of duplicate affiliate links")

        from django.db.models import Count

        # Find products that have multiple affiliate links for the same creator
        duplicates_query = AffiliateLink.objects.values(
            'creator', 'product_id'
        ).annotate(
            count=Count('id')
        ).filter(count__gt=1, link_status='ACTIVE')

        duplicates = list(duplicates_query)

        if not duplicates:
            logger.info("✅ No duplicate affiliate links found")
            return {
                "duplicate_groups": 0,
                "records_removed": 0,
                "records_kept": 0,
                "errors": []
            }

        logger.info(f"🔍 Found {len(duplicates)} groups of duplicate affiliate links")

        records_removed = 0
        records_kept = 0
        errors = []

        with transaction.atomic():
            for duplicate_group in duplicates:
                try:
                    creator = duplicate_group['creator']
                    product_id = duplicate_group['product_id']
                    count = duplicate_group['count']

                    logger.info(f"🔄 Processing {count} duplicate affiliate links for {creator} - product {product_id}")

                    # Get all affiliate links for this creator/product combination
                    links = AffiliateLink.objects.filter(
                        creator=creator,
                        product_id=product_id,
                        link_status='ACTIVE'
                    ).order_by('-used_commission_rate', '-generated_at')

                    # Keep the first one (highest commission rate, most recent)
                    best_link = links.first()
                    records_kept += 1

                    # Remove the rest
                    duplicates_to_remove = links.exclude(id=best_link.id)
                    removed_count = duplicates_to_remove.count()
                    duplicates_to_remove.delete()

                    records_removed += removed_count
                    logger.info(f"✅ Kept link with {best_link.used_commission_rate/100:.2f}% commission, removed {removed_count} duplicates")

                except Exception as e:
                    error_msg = f"Failed to cleanup duplicate affiliate links for {duplicate_group}: {str(e)}"
                    logger.error(f"❌ {error_msg}")
                    errors.append(error_msg)

        result = {
            "duplicate_groups": len(duplicates),
            "records_removed": records_removed,
            "records_kept": records_kept,
            "errors": errors
        }

        logger.info(f"🎉 Duplicate affiliate links cleanup completed: {result}")
        return result
