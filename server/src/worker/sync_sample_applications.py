from celery import shared_task, chain
from typing import Dict, Any, List
from core.logger import logger
from core.constants import CeleryQueue
from tiktok.models import TTCreator, Campaign, CampaignProduct
from tiktok.services.sample_applications import SampleApplicationService
from tiktok.services.sample_product_matching import SampleProductMatchingService
from tiktok.services.affiliate_links import AffiliateLinkService
from tiktok.services.campaigns import CampaignService
from tiktok.services.campaign_products import CampaignProductService
from integration.tiktok import CreatorAPI, PartnerAPI
from django.core import serializers
import json
from utils.api_retry import retry_tiktok_api_call, CircuitBreakerError, get_circuit_breaker_status


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:daily_sample_workflow")
def daily_sample_workflow():
    """
    Master task that runs the ENTIRE daily workflow SEQUENTIALLY.

    This task chains ALL daily tasks in order, waiting for each to complete:
    1. sync_all_showcase_products - Gets commission rates from TikTok (needed first)
    2. sync_all_sample_applications - Syncs all sample applications (takes 5+ hours)
    3. sync_campaigns_daily - Syncs campaigns and products (needs fresh sample data)
    4. match_sample_products - Creates SampleProductMatch records
    5. generate_affiliate_links - Generates affiliate links for better commissions
    6. replace_showcase_products - Replaces showcase products with higher commissions
    7. collect_daily_metrics - Collects system-wide daily metrics
    8. update_creator_metrics - Updates per-creator metrics (GMV, products substituted)

    Schedule: 00:00 GMT+0 (starts the entire workflow at midnight)

    Using Celery's chain() ensures each task waits for the previous one to complete,
    solving the issue where fixed-time scheduling caused tasks to overlap.
    """
    logger.info("🚀 Starting daily workflow - running ALL tasks sequentially")

    try:
        # Import tasks by name to avoid circular imports
        from config.celery import app

        # Get task signatures for ALL daily tasks
        sync_showcase_task = app.signature(f"{CeleryQueue.DEFAULT}:sync_all_showcase_products")
        sync_sample_task = app.signature(f"{CeleryQueue.DEFAULT}:sync_all_sample_applications")
        sync_campaigns_task = app.signature(f"{CeleryQueue.DEFAULT}:sync_campaigns_daily")
        match_task = app.signature(f"{CeleryQueue.DEFAULT}:match_sample_products")
        generate_task = app.signature(f"{CeleryQueue.DEFAULT}:generate_affiliate_links")
        replace_task = app.signature(f"{CeleryQueue.DEFAULT}:replace_showcase_products")
        collect_metrics_task = app.signature(f"{CeleryQueue.DEFAULT}:collect_daily_metrics")
        update_creator_metrics_task = app.signature(f"{CeleryQueue.DEFAULT}:update_creator_metrics")

        # Create and execute the chain
        # Each task will wait for the previous one to complete
        workflow = chain(
            sync_showcase_task,
            sync_sample_task,
            sync_campaigns_task,
            match_task,
            generate_task,
            replace_task,
            collect_metrics_task,
            update_creator_metrics_task
        )

        logger.info("📋 Workflow chain created:")
        logger.info("   1️⃣ sync_all_showcase_products")
        logger.info("   2️⃣ sync_all_sample_applications")
        logger.info("   3️⃣ sync_campaigns_daily")
        logger.info("   4️⃣ match_sample_products")
        logger.info("   5️⃣ generate_affiliate_links")
        logger.info("   6️⃣ replace_showcase_products")
        logger.info("   7️⃣ collect_daily_metrics")
        logger.info("   8️⃣ update_creator_metrics")

        # Execute the chain asynchronously
        result = workflow.apply_async()

        logger.info(f"✅ Workflow chain started with task ID: {result.id}")

        return {
            "status": "started",
            "message": "Daily workflow chain started (8 tasks)",
            "chain_id": result.id,
            "tasks": [
                "sync_all_showcase_products",
                "sync_all_sample_applications",
                "sync_campaigns_daily",
                "match_sample_products",
                "generate_affiliate_links",
                "replace_showcase_products",
                "collect_daily_metrics",
                "update_creator_metrics"
            ]
        }

    except Exception as e:
        error_msg = f"Failed to start daily workflow: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return {
            "status": "error",
            "error": error_msg
        }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:sync_all_sample_applications")
def sync_all_sample_applications():
    """
    Daily task to sync sample applications for all TikTok creators.
    This task runs automatically at GMT+0 00:00 AM every day.
    """
    logger.info("Starting daily sync of sample applications for all creators")
    
    creator_api = CreatorAPI()
    sample_app_service = SampleApplicationService()
    
    # Get all TikTok creators with valid User records
    creators = TTCreator.objects.select_related('discord_id').filter(discord_id__isnull=False)
    total_creators = creators.count()

    if total_creators == 0:
        logger.info("No TikTok creators found to sync")
        return {"status": "completed", "creators_processed": 0, "total_applications": 0}

    logger.info(f"Found {total_creators} creators to sync sample applications")

    # Get unique Discord IDs to avoid processing duplicates
    processed_discord_ids = set()
    processed_creators = 0
    total_applications_synced = 0
    failed_creators = []
    skipped_duplicates = 0

    for creator in creators:
        try:
            discord_id = creator.discord_id.discord_id

            # Skip if we've already processed this Discord ID
            if discord_id in processed_discord_ids:
                skipped_duplicates += 1
                logger.info(f"Skipping duplicate Discord ID: {discord_id} (Creator: {creator.username})")
                continue

            # Add to processed set
            processed_discord_ids.add(discord_id)

            logger.info(f"Syncing sample applications for creator: {creator.username} (Discord ID: {discord_id})")

            # STEP 1: Sync showcase products first to get commission rates
            logger.info(f"📦 Syncing showcase products for {creator.username}...")
            try:
                from tiktok.services.showcase_products import ShowcaseProductService
                showcase_service = ShowcaseProductService()
                showcase_result = showcase_service.sync_showcase_products_for_creator(discord_id)

                if showcase_result['success']:
                    saved_count = showcase_result.get('saved_count', 0)
                    removed_count = showcase_result.get('removed_count', 0)
                    total_from_api = showcase_result.get('total_from_api', 0)
                    logger.info(f"✅ Showcase products synced: {saved_count} new products created (replaced {removed_count} old products), {total_from_api} total from API")
                else:
                    logger.warning(f"⚠️ Showcase products sync failed: {showcase_result['message']}")
            except Exception as e:
                logger.error(f"❌ Error syncing showcase products for {creator.username}: {e}")

            # STEP 2: Fetch sample applications from TikTok API
            sample_applications_data = creator_api.search_sample_applications(
                discord_id=discord_id,
                application_statuses=["PENDING", "AWAITING_SHIPMENT"]
            )
            
            # Save to database and detect NEW applications
            sample_applications_list = sample_applications_data.get('sample_applications', [])
            save_result = sample_app_service.save_sample_applications(
                discord_id=discord_id,
                sample_applications_data=sample_applications_list
            )

            processed_creators += 1
            saved_count = save_result.get('saved_count', 0)
            new_count = save_result.get('new_count', 0)
            new_app_ids = save_result.get('new_application_ids', [])
            new_product_ids = save_result.get('new_product_ids', [])

            total_applications_synced += saved_count

            logger.info(f"Successfully synced {saved_count} sample applications for creator {creator.username}")

            if new_count > 0:
                logger.info(f"🚨 ALERT: {new_count} NEW sample applications found for {creator.username}!")
                logger.info(f"🆔 NEW Application IDs: {new_app_ids}")
                logger.info(f"🛍️ NEW Product IDs: {new_product_ids}")
            
        except Exception as e:
            logger.error(f"Failed to sync sample applications for creator {creator.username} (Discord ID: {discord_id}): {e}")
            failed_creators.append({
                "username": creator.username,
                "discord_id": discord_id,
                "error": str(e)
            })
            continue
    
    # Log summary
    success_rate = (processed_creators / total_creators) * 100 if total_creators > 0 else 0
    logger.info(f"Daily sync completed: {processed_creators}/{total_creators} creators processed ({success_rate:.1f}% success rate)")
    logger.info(f"Total sample applications synced: {total_applications_synced}")

    if skipped_duplicates > 0:
        logger.info(f"Skipped {skipped_duplicates} duplicate Discord IDs")

    if failed_creators:
        logger.warning(f"Failed to sync {len(failed_creators)} creators: {failed_creators}")

    return {
        "status": "completed",
        "creators_processed": processed_creators,
        "total_creators": total_creators,
        "total_applications": total_applications_synced,
        "failed_creators": failed_creators,
        "success_rate": f"{success_rate:.1f}%",
        "skipped_duplicates": skipped_duplicates,
        "unique_discord_ids_processed": len(processed_discord_ids)
    }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:sync_creator_sample_applications")
def sync_creator_sample_applications(discord_id: str):
    """
    Task to sync sample applications for a specific creator.
    Can be called manually or as part of other workflows.
    
    Args:
        discord_id: Discord ID of the creator to sync
    """
    logger.info(f"Starting sample applications sync for creator with Discord ID: {discord_id}")
    
    try:
        creator_api = CreatorAPI()
        sample_app_service = SampleApplicationService()
        
        # Get creator info
        creator = TTCreator.objects.select_related('discord_id').get(discord_id__discord_id=discord_id)
        
        # Fetch sample applications from TikTok API
        sample_applications_data = creator_api.search_sample_applications(
            discord_id=discord_id,
            application_statuses=["PENDING", "AWAITING_SHIPMENT"]
        )
        
        # Save to database and detect NEW applications
        sample_applications_list = sample_applications_data.get('sample_applications', [])
        save_result = sample_app_service.save_sample_applications(
            discord_id=discord_id,
            sample_applications_data=sample_applications_list
        )

        saved_count = save_result.get('saved_count', 0)
        new_count = save_result.get('new_count', 0)
        new_app_ids = save_result.get('new_application_ids', [])
        new_product_ids = save_result.get('new_product_ids', [])

        logger.info(f"Successfully synced {saved_count} sample applications for creator {creator.username}")

        if new_count > 0:
            logger.info(f"🚨 ALERT: {new_count} NEW sample applications found for {creator.username}!")
            logger.info(f"🆔 NEW Application IDs: {new_app_ids}")
            logger.info(f"🛍️ NEW Product IDs: {new_product_ids}")

        return {
            "status": "success",
            "creator": creator.username,
            "discord_id": discord_id,
            "applications_synced": saved_count,
            "new_applications_found": new_count,
            "new_application_ids": new_app_ids,
            "new_product_ids": new_product_ids
        }
        
    except TTCreator.DoesNotExist:
        error_msg = f"Creator with Discord ID {discord_id} not found"
        logger.error(error_msg)
        return {"status": "error", "error": error_msg}
        
    except Exception as e:
        error_msg = f"Failed to sync sample applications for Discord ID {discord_id}: {e}"
        logger.error(error_msg)
        return {"status": "error", "error": error_msg}


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:sync_all_showcase_products")
def sync_all_showcase_products(clear_all_first=False, use_upsert=True):
    """
    Daily task to sync showcase products for all TikTok creators.
    This task gets product IDs and commission rates from TikTok showcase products API.

    NEW BEHAVIOR (use_upsert=True - default):
    - Keeps existing showcase products (doesn't delete them)
    - Updates existing products with new commission rates
    - Adds new products that don't exist yet
    - Gradually builds complete product list over time (works around 2000 API limit)

    LEGACY BEHAVIOR (use_upsert=False, clear_all_first=True):
    - Clears all showcase products first
    - Creates new products from API response

    Args:
        clear_all_first (bool): If True, clears all showcase products before syncing (legacy mode).
                               Default is now False to preserve historical products.
        use_upsert (bool): If True, uses upsert logic to preserve historical products (default: True)
    """
    logger.info("🚀 Starting daily sync of showcase products for all creators")

    if use_upsert:
        logger.info("📊 Using UPSERT mode - preserving existing products, updating/adding from API")
        logger.info("💡 This builds up complete product list over time (works around 2000 product API limit)")
    elif clear_all_first:
        logger.info("🗑️ LEGACY MODE: Clearing all existing showcase products first")
        from utils.database_helpers import clear_and_reset_showcase_products
        deletion_stats = clear_and_reset_showcase_products()
        total_deleted = deletion_stats.get('tiktok_showcase_products', 0)
        logger.info(f"✅ Cleared {total_deleted} showcase products with sequence reset")
    else:
        logger.info("🔄 Using per-creator deletion (preserves ID sequence)")

    # Get all TikTok creators with valid User records
    creators = TTCreator.objects.select_related('discord_id').filter(discord_id__isnull=False)
    total_creators = creators.count()

    if total_creators == 0:
        logger.info("No TikTok creators found to sync showcase products")
        return {"status": "completed", "creators_processed": 0, "total_products": 0}

    logger.info(f"📊 Found {total_creators} TikTok creators to sync showcase products")

    # Get unique Discord IDs to avoid processing duplicates
    processed_discord_ids = set()
    processed_creators = 0
    total_products_saved = 0
    total_products_updated = 0
    failed_creators = []
    skipped_duplicates = 0

    for creator in creators:
        try:
            discord_id = creator.discord_id.discord_id

            # Skip if we've already processed this Discord ID
            if discord_id in processed_discord_ids:
                skipped_duplicates += 1
                logger.info(f"Skipping duplicate Discord ID: {discord_id} (Creator: {creator.username})")
                continue

            # Add to processed set
            processed_discord_ids.add(discord_id)

            logger.info(f"📦 Syncing showcase products for creator: {creator.username} (Discord ID: {discord_id})")

            # Sync showcase products
            from tiktok.services.showcase_products import ShowcaseProductService
            showcase_service = ShowcaseProductService()
            showcase_result = showcase_service.sync_showcase_products_for_creator(
                discord_id,
                skip_deletion=clear_all_first if not use_upsert else True,  # Skip deletion in upsert mode
                use_upsert=use_upsert
            )

            if showcase_result['success']:
                processed_creators += 1
                saved_count = showcase_result.get('saved_count', 0)
                updated_count = showcase_result.get('updated_count', 0)
                total_from_api = showcase_result.get('total_from_api', 0)

                total_products_saved += saved_count
                total_products_updated += updated_count

                if use_upsert:
                    net_change = showcase_result.get('net_change', 0)
                    total_after = showcase_result.get('total_after_sync', 0)
                    logger.info(f"✅ {creator.username}: +{saved_count} new, {updated_count} updated, {total_after} total (net: {net_change:+d})")
                else:
                    removed_count = showcase_result.get('removed_count', 0)
                    logger.info(f"✅ {creator.username}: {saved_count} created (replaced {removed_count}), {total_from_api} from API")
            else:
                failed_creators.append(creator.username)
                logger.error(f"❌ Failed to sync showcase products for {creator.username}: {showcase_result.get('message', 'Unknown error')}")

        except Exception as e:
            failed_creators.append(creator.username)
            logger.error(f"❌ Error processing creator {creator.username}: {e}")
            continue

    # Calculate success rate
    success_rate = (processed_creators / len(processed_discord_ids)) * 100 if processed_discord_ids else 0

    logger.info(f"🎉 Showcase products sync completed!")
    logger.info(f"📊 Summary:")
    logger.info(f"   - Mode: {'UPSERT (preserving history)' if use_upsert else 'REPLACE (legacy)'}")
    logger.info(f"   - Total creators found: {total_creators}")
    logger.info(f"   - Unique Discord IDs: {len(processed_discord_ids)}")
    logger.info(f"   - Successfully processed: {processed_creators}")
    logger.info(f"   - Failed: {len(failed_creators)}")
    logger.info(f"   - Skipped duplicates: {skipped_duplicates}")
    logger.info(f"   - Success rate: {success_rate:.1f}%")
    logger.info(f"   - New products saved: {total_products_saved}")
    logger.info(f"   - Products updated: {total_products_updated}")

    if failed_creators:
        logger.warning(f"⚠️ Failed creators: {failed_creators}")

    return {
        "status": "completed",
        "mode": "upsert" if use_upsert else "replace",
        "creators_processed": processed_creators,
        "total_creators": total_creators,
        "total_products_saved": total_products_saved,
        "total_products_updated": total_products_updated,
        "failed_creators": failed_creators,
        "success_rate": f"{success_rate:.1f}%",
        "skipped_duplicates": skipped_duplicates,
        "unique_discord_ids_processed": len(processed_discord_ids)
    }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:match_sample_products")
def match_sample_products():
    """
    Daily task to match sample applications with campaign products.
    This task runs automatically 15 minutes after sample applications sync.

    Creates SampleProductMatch records for products that exist in both:
    - Sample applications (from creators requesting samples - LAST DAY ONLY)
    - Campaign products (from partner campaigns with commission rates)

    Note: Only processes sample applications detected in the last 24 hours,
    not all historical records in the NewSampleApplication table.
    """
    logger.info("🔍 Starting daily sample product matching process")

    try:
        # Initialize the matching service
        matching_service = SampleProductMatchingService()

        # Run the matching process
        result = matching_service.match_new_sample_applications()

        # Log results
        logger.info(f"🎉 Sample product matching completed:")
        logger.info(f"   📊 Total sample apps processed: {result['total_sample_apps']}")
        logger.info(f"   🎯 Matches found: {result['matches_found']}")
        logger.info(f"   ✅ New matches created: {result['matches_created']}")
        logger.info(f"   🔄 Existing matches updated: {result['matches_updated']}")
        logger.info(f"   ❌ No matches found: {result['no_matches']}")
        logger.info(f"   🚨 Errors: {len(result['errors'])}")

        if result['errors']:
            logger.warning("⚠️ Errors encountered during matching:")
            for error in result['errors']:
                logger.warning(f"   - {error}")

        # Note: Affiliate link generation and showcase replacement now happens
        # automatically within the matching service when better commissions are found

        # Add status and return
        result['status'] = 'completed'
        return result

    except Exception as e:
        error_msg = f"Failed to match sample products: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return {
            "status": "error",
            "error": error_msg,
            "total_sample_apps": 0,
            "matches_found": 0,
            "matches_created": 0,
            "matches_updated": 0,
            "no_matches": 0,
            "errors": [error_msg]
        }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:generate_affiliate_links")
def generate_affiliate_links():
    """
    Daily task to generate affiliate links for matches with better commission rates.

    This task runs 30 minutes after match_sample_products to ensure:
    - All SampleProductMatch records are created
    - TikTok API has time to process previous operations

    Schedule: 02:30 GMT+0 (30 min after match_sample_products at 02:00)

    Note: Showcase product replacement is handled by a separate task
    (replace_showcase_products) that runs 30 minutes after this one.
    """
    logger.info("🔗 Starting daily affiliate link generation")

    try:
        affiliate_service = AffiliateLinkService()
        result = affiliate_service.generate_links_for_better_commissions()

        logger.info(f"✅ Affiliate link generation completed: {result['links_generated']} links generated")

        return {
            "status": "completed",
            "links_generated": result.get("links_generated", 0),
            "links_failed": result.get("links_failed", 0),
            "links_skipped_duplicate": result.get("links_skipped_duplicate", 0),
            "links_skipped_unavailable": result.get("links_skipped_unavailable", 0),
            "total_matches": result.get("total_matches", 0),
            "errors": result.get("errors", [])
        }

    except Exception as e:
        error_msg = f"Failed to generate affiliate links: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return {
            "status": "error",
            "error": error_msg,
            "links_generated": 0
        }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:replace_showcase_products")
def replace_showcase_products():
    """
    Daily task to replace showcase products with higher commission versions.

    This task runs 30 minutes after generate_affiliate_links to ensure:
    - All AffiliateLink records are created
    - TikTok API has time to process previous operations
    - Proper delay between remove and add API calls

    Schedule: 03:00 GMT+0 (30 min after generate_affiliate_links at 02:30)

    Operations:
    1. Remove old product from showcase
    2. Add same product back with new affiliate link (higher commission)
    3. Create ShowcaseUpdate records for tracking
    """
    logger.info("🔄 Starting daily showcase product replacement")

    try:
        affiliate_service = AffiliateLinkService()
        result = affiliate_service.replace_showcase_products_with_better_commissions()

        logger.info(f"✅ Showcase replacement completed: {result['products_replaced']} products replaced")

        return {
            "status": "completed",
            "products_replaced": result.get("products_replaced", 0),
            "total_processed": result.get("total_processed", 0),
            "skipped_invalid_token": result.get("skipped_invalid_token", 0),
            "processing_time": result.get("processing_time", 0),
            "errors": result.get("errors", [])
        }

    except Exception as e:
        error_msg = f"Failed to replace showcase products: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return {
            "status": "error",
            "error": error_msg,
            "products_replaced": 0
        }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:sync_campaigns_and_products")
def sync_campaigns_and_products():
    """
    Daily task to refresh campaigns and campaign products.
    This task uses a backup-and-restore approach to handle API failures gracefully.
    Runs automatically as part of the daily workflow.

    Fetches campaigns from multiple sources:
    - EXCLUSIVE_TIKTOK_SHOP campaigns with query_type_filter="JOINED" and status="UNSPECIFIED"
    - MY_CAMPAIGNS with query_type_filter="DEFAULT" and status="ONGOING"
    - SELLER_CAMPAIGNS with query_type_filter="JOINED" and status="ONGOING"
    - GS_SELLING_CAMPAIGNS with query_type_filter="DEFAULT" and status="ONGOING"

    Features:
    - Removes duplicate campaigns across different sources
    - Filters out CLOSED campaigns automatically
    - Uses POST /v1/tiktok/partner/campaigns/products/sync-all/ for campaign products

    Safety mechanism:
    1. Create backup of existing data
    2. Test API connectivity before deleting data
    3. Only delete old data if API calls succeed
    4. Restore backup if API calls fail after deletion
    """
    logger.info("🚀 Starting daily sync of campaigns and campaign products")
    logger.info("🛡️ Using backup-and-restore approach for API failure safety")

    try:
        # Initialize services
        partner_api = PartnerAPI()
        campaign_service = CampaignService()
        campaign_product_service = CampaignProductService()

        # Step 1: Create backup of existing data before any changes
        logger.info("💾 Step 1: Creating backup of existing campaigns and campaign products...")
        backup_data = _create_campaigns_backup()

        campaigns_count = backup_data['campaigns_count']
        campaign_products_count = backup_data['campaign_products_count']

        logger.info(f"✅ Backup created: {campaigns_count} campaigns, {campaign_products_count} campaign products")

        # Step 2: Test API connectivity BEFORE deleting any data
        logger.info("🔍 Step 2: Testing TikTok API connectivity with enhanced retry mechanism...")

        try:
            # Log circuit breaker status
            cb_status = get_circuit_breaker_status()
            logger.info(f"🔧 Circuit breaker status: {cb_status['state']} (failures: {cb_status['failure_count']})")

            # Test API call with enhanced retry - fetch campaigns from multiple sources
            logger.info("🔄 Fetching campaigns from multiple campaign types...")

            all_campaigns_data = []

            # 1. EXCLUSIVE_TIKTOK_SHOP campaigns
            logger.info("📋 Fetching EXCLUSIVE_TIKTOK_SHOP campaigns...")
            exclusive_campaigns = retry_tiktok_api_call(
                partner_api.get_campaigns,
                campaign_type="EXCLUSIVE_TIKTOK_SHOP",
                query_type_filter="JOINED",
                status="UNSPECIFIED"  # String value for EXCLUSIVE_TIKTOK_SHOP
            )
            if exclusive_campaigns:
                # Add campaign_type to each campaign for proper categorization
                for campaign in exclusive_campaigns:
                    campaign['campaign_type'] = 'EXCLUSIVE_TIKTOK_SHOP'
                all_campaigns_data.extend(exclusive_campaigns)
                logger.info(f"✅ Found {len(exclusive_campaigns)} EXCLUSIVE_TIKTOK_SHOP campaigns")

            # 2. MY_CAMPAIGNS with ONGOING status
            logger.info("📋 Fetching MY_CAMPAIGNS with ONGOING status...")
            try:
                from integration.tiktok import CampaignStatus
                my_campaigns = retry_tiktok_api_call(
                    partner_api.get_campaigns,
                    campaign_type="MY_CAMPAIGNS",
                    query_type_filter="DEFAULT",
                    status=CampaignStatus.ONGOING
                )
                if my_campaigns:
                    # Add campaign_type to each campaign for proper categorization
                    for campaign in my_campaigns:
                        campaign['campaign_type'] = 'MY_CAMPAIGNS'
                    all_campaigns_data.extend(my_campaigns)
                    logger.info(f"✅ Found {len(my_campaigns)} MY_CAMPAIGNS")
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch MY_CAMPAIGNS: {e}")

            # 3. SELLER_CAMPAIGNS with JOINED filter and ONGOING status
            logger.info("📋 Fetching SELLER_CAMPAIGNS with JOINED filter...")
            try:
                seller_campaigns = retry_tiktok_api_call(
                    partner_api.get_campaigns,
                    campaign_type="SELLER_CAMPAIGNS",
                    query_type_filter="JOINED",
                    status=CampaignStatus.ONGOING
                )
                if seller_campaigns:
                    # Add campaign_type to each campaign for proper categorization
                    for campaign in seller_campaigns:
                        campaign['campaign_type'] = 'SELLER_CAMPAIGNS'
                    all_campaigns_data.extend(seller_campaigns)
                    logger.info(f"✅ Found {len(seller_campaigns)} SELLER_CAMPAIGNS")
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch SELLER_CAMPAIGNS: {e}")

            # 4. GS_SELLING_CAMPAIGNS with DEFAULT filter and ONGOING status
            logger.info("📋 Fetching GS_SELLING_CAMPAIGNS with DEFAULT filter...")
            try:
                gs_campaigns = retry_tiktok_api_call(
                    partner_api.get_campaigns,
                    campaign_type="GS_SELLING_CAMPAIGNS",
                    query_type_filter="DEFAULT",
                    status=CampaignStatus.ONGOING
                )
                if gs_campaigns:
                    # Add campaign_type to each campaign for proper categorization
                    for campaign in gs_campaigns:
                        campaign['campaign_type'] = 'GS_SELLING_CAMPAIGNS'
                    all_campaigns_data.extend(gs_campaigns)
                    logger.info(f"✅ Found {len(gs_campaigns)} GS_SELLING_CAMPAIGNS")
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch GS_SELLING_CAMPAIGNS: {e}")

            # Remove duplicate campaigns based on campaign ID
            if all_campaigns_data:
                seen_ids = set()
                unique_campaigns = []
                for campaign in all_campaigns_data:
                    campaign_id = campaign.get('id')
                    if campaign_id and campaign_id not in seen_ids:
                        seen_ids.add(campaign_id)
                        unique_campaigns.append(campaign)

                campaigns_data = unique_campaigns
                total_fetched = len(all_campaigns_data)
                duplicates_removed = total_fetched - len(campaigns_data)

                logger.info(f"🔍 Deduplication results:")
                logger.info(f"   • Total campaigns fetched: {total_fetched}")
                logger.info(f"   • Duplicates removed: {duplicates_removed}")
                logger.info(f"   • Unique campaigns: {len(campaigns_data)}")
            else:
                campaigns_data = []

            if not campaigns_data:
                logger.warning("⚠️ No campaigns returned from TikTok API")
                # Don't delete existing data if API returns no data
                return {
                    "status": "completed",
                    "campaigns_deleted": 0,
                    "campaign_products_deleted": 0,
                    "campaigns_fetched": 0,
                    "campaigns_saved": 0,
                    "campaign_products_saved": 0,
                    "backup_used": False,
                    "errors": ["No campaigns returned from TikTok API - kept existing data"]
                }

            # Filter out CLOSED campaigns as requested
            original_count = len(campaigns_data)
            campaigns_data = [campaign for campaign in campaigns_data if campaign.get('status') != 'CLOSED']
            filtered_count = len(campaigns_data)
            closed_count = original_count - filtered_count

            logger.info(f"📊 Campaign filtering results:")
            logger.info(f"   • Total campaigns fetched: {original_count}")
            logger.info(f"   • CLOSED campaigns filtered out: {closed_count}")
            logger.info(f"   • Active campaigns to process: {filtered_count}")

            if not campaigns_data:
                logger.warning("⚠️ No active campaigns remaining after filtering out CLOSED campaigns")
                # Don't delete existing data if no active campaigns
                return {
                    "status": "completed",
                    "campaigns_deleted": 0,
                    "campaign_products_deleted": 0,
                    "campaigns_fetched": original_count,
                    "campaigns_saved": 0,
                    "campaign_products_saved": 0,
                    "backup_used": False,
                    "errors": [f"All {original_count} campaigns were CLOSED - kept existing data"]
                }

            logger.info(f"✅ API connectivity test successful: {filtered_count} active campaigns available")

            # Step 3: API is working, now safe to remove existing data
            logger.info("🗑️ Step 3: API confirmed working - removing existing campaigns and campaign products...")

            from utils.database_helpers import clear_and_reset_tables
            deletion_stats = clear_and_reset_tables(CampaignProduct, Campaign)
            actual_campaigns_deleted = deletion_stats.get('tiktok_campaigns', 0)
            actual_products_deleted = deletion_stats.get('tiktok_campaign_products', 0)

            logger.info(f"✅ Cleared {actual_products_deleted} campaign products and {actual_campaigns_deleted} campaigns")
            logger.info("✅ Auto-increment sequences reset - new records will start from ID 1")

            # Step 4: Save campaigns to database using the service
            logger.info("💾 Step 4: Saving active campaigns from all sources to database...")

            save_result = campaign_service.save_campaigns_from_api(
                campaigns_data=campaigns_data,
                campaign_type="MIXED"  # Mixed campaign types from multiple sources
            )

            logger.info(f"✅ Campaign save result: {save_result.get('saved_count', 0)} saved, {save_result.get('updated_count', 0)} updated")

            # Step 5: Fetch and save campaign products using the service directly
            logger.info("📥 Step 5: Fetching and saving campaign products...")

            # Use the CampaignProductService directly to sync all campaign products
            products_result = campaign_product_service.fetch_and_save_all_campaign_products()

            logger.info(f"✅ Campaign products result: {products_result.get('total_products_saved', 0)} saved, {products_result.get('total_products_updated', 0)} updated")

            # Prepare final result
            result = {
                "status": "completed",
                "campaigns_deleted": actual_campaigns_deleted,
                "campaign_products_deleted": actual_products_deleted,
                "campaigns_fetched": len(campaigns_data),
                "campaigns_saved": save_result.get('saved_count', 0),
                "campaigns_updated": save_result.get('updated_count', 0),
                "campaigns_skipped": save_result.get('skipped_count', 0),
                "campaign_products_saved": products_result.get('total_products_saved', 0),
                "campaign_products_updated": products_result.get('total_products_updated', 0),
                "successful_campaigns": products_result.get('successful_campaigns', 0),
                "failed_campaigns": products_result.get('failed_campaigns', 0),
                "backup_used": False,
                "errors": save_result.get('errors', []) + products_result.get('errors', [])
            }

            logger.info(f"🎉 Daily campaigns and products sync completed successfully!")
            logger.info(f"📊 Summary: Deleted {actual_campaigns_deleted} campaigns + {actual_products_deleted} products, "
                       f"Saved {save_result.get('saved_count', 0)} campaigns + {products_result.get('total_products_saved', 0)} products")

            return result

        except CircuitBreakerError as cb_error:
            error_msg = f"Circuit breaker is open - TikTok API is temporarily unavailable: {str(cb_error)}"
            logger.error(f"🚨 {error_msg}")

            # Circuit breaker is open - don't delete data, keep existing data
            return {
                "status": "error",
                "campaigns_deleted": 0,
                "campaign_products_deleted": 0,
                "campaigns_fetched": 0,
                "campaigns_saved": 0,
                "campaign_products_saved": 0,
                "backup_used": False,
                "circuit_breaker_open": True,
                "error": error_msg,
                "errors": [error_msg, "Existing data preserved due to circuit breaker protection"]
            }

        except Exception as api_error:
            error_msg = f"Failed to fetch campaigns/products from TikTok API: {str(api_error)}"
            logger.error(f"❌ {error_msg}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            # Log final circuit breaker status
            cb_status = get_circuit_breaker_status()
            logger.info(f"🔧 Final circuit breaker status: {cb_status['state']} (failures: {cb_status['failure_count']})")

            # Check if we already deleted data and need to restore backup
            current_campaigns_count = Campaign.objects.count()
            current_products_count = CampaignProduct.objects.count()

            if current_campaigns_count == 0 and current_products_count == 0 and (campaigns_count > 0 or campaign_products_count > 0):
                logger.warning("🚨 Data was deleted but API failed - attempting to restore from backup...")
                restore_result = _restore_campaigns_backup(backup_data)

                if restore_result['success']:
                    logger.info(f"✅ Successfully restored {restore_result['campaigns_restored']} campaigns and {restore_result['products_restored']} products from backup")
                    return {
                        "status": "error_with_backup_restored",
                        "campaigns_deleted": campaigns_count,
                        "campaign_products_deleted": campaign_products_count,
                        "campaigns_fetched": 0,
                        "campaigns_saved": 0,
                        "campaign_products_saved": 0,
                        "backup_used": True,
                        "campaigns_restored": restore_result['campaigns_restored'],
                        "products_restored": restore_result['products_restored'],
                        "error": error_msg,
                        "errors": [error_msg, "Data restored from backup due to API failure"]
                    }
                else:
                    logger.error(f"❌ Failed to restore backup: {restore_result['error']}")
                    return {
                        "status": "error_backup_restore_failed",
                        "campaigns_deleted": campaigns_count,
                        "campaign_products_deleted": campaign_products_count,
                        "campaigns_fetched": 0,
                        "campaigns_saved": 0,
                        "campaign_products_saved": 0,
                        "backup_used": False,
                        "error": error_msg,
                        "errors": [error_msg, f"Backup restore also failed: {restore_result['error']}"]
                    }
            else:
                # Data wasn't deleted yet, so no restore needed
                return {
                    "status": "error",
                    "campaigns_deleted": 0,
                    "campaign_products_deleted": 0,
                    "campaigns_fetched": 0,
                    "campaigns_saved": 0,
                    "campaign_products_saved": 0,
                    "backup_used": False,
                    "error": error_msg,
                    "errors": [error_msg]
                }

    except Exception as e:
        error_msg = f"Failed to sync campaigns and products: {str(e)}"
        logger.error(f"❌ {error_msg}")
        import traceback
        logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

        return {
            "status": "error",
            "error": error_msg,
            "campaigns_deleted": 0,
            "campaign_products_deleted": 0,
            "campaigns_fetched": 0,
            "campaigns_saved": 0,
            "campaign_products_saved": 0,
            "errors": [error_msg]
        }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:sync_campaigns_daily")
def sync_campaigns_daily():
    """
    Daily incremental task to sync campaigns with intelligent diffing.

    This task compares today's campaigns from TikTok API with existing campaigns in the database:
    - Deletes campaigns that are no longer available (and their products from campaign_products table)
    - Adds new campaigns and fetches their products
    - Updates existing campaigns with fresh data

    This is more efficient than the full sync as it only processes changes.
    Runs automatically as part of the daily workflow.
    """
    logger.info("🚀 Starting daily incremental campaign sync")

    try:
        # Initialize services
        partner_api = PartnerAPI()
        campaign_service = CampaignService()
        campaign_product_service = CampaignProductService()

        # Step 1: Get existing campaign IDs from database
        logger.info("📋 Step 1: Getting existing campaigns from database...")
        existing_campaign_ids = set(Campaign.objects.values_list('campaign_id', flat=True))
        logger.info(f"✅ Found {len(existing_campaign_ids)} existing campaigns in database")

        # Step 2: Fetch today's campaigns from TikTok API
        logger.info("🔄 Step 2: Fetching today's campaigns from TikTok API...")

        all_campaigns_data = []

        try:
            # Log circuit breaker status
            cb_status = get_circuit_breaker_status()
            logger.info(f"🔧 Circuit breaker status: {cb_status['state']} (failures: {cb_status['failure_count']})")

            # 1. EXCLUSIVE_TIKTOK_SHOP campaigns
            logger.info("📋 Fetching EXCLUSIVE_TIKTOK_SHOP campaigns...")
            exclusive_campaigns = retry_tiktok_api_call(
                partner_api.get_campaigns,
                campaign_type="EXCLUSIVE_TIKTOK_SHOP",
                query_type_filter="JOINED",
                status="UNSPECIFIED"
            )
            if exclusive_campaigns:
                # Add campaign_type to each campaign for proper categorization
                for campaign in exclusive_campaigns:
                    campaign['campaign_type'] = 'EXCLUSIVE_TIKTOK_SHOP'
                all_campaigns_data.extend(exclusive_campaigns)
                logger.info(f"✅ Found {len(exclusive_campaigns)} EXCLUSIVE_TIKTOK_SHOP campaigns")

            # 2. MY_CAMPAIGNS with ONGOING status
            logger.info("📋 Fetching MY_CAMPAIGNS with ONGOING status...")
            try:
                from integration.tiktok import CampaignStatus
                my_campaigns = retry_tiktok_api_call(
                    partner_api.get_campaigns,
                    campaign_type="MY_CAMPAIGNS",
                    query_type_filter="DEFAULT",
                    status=CampaignStatus.ONGOING
                )
                if my_campaigns:
                    # Add campaign_type to each campaign for proper categorization
                    for campaign in my_campaigns:
                        campaign['campaign_type'] = 'MY_CAMPAIGNS'
                    all_campaigns_data.extend(my_campaigns)
                    logger.info(f"✅ Found {len(my_campaigns)} MY_CAMPAIGNS")
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch MY_CAMPAIGNS: {e}")

            # 3. SELLER_CAMPAIGNS with JOINED filter and ONGOING status
            logger.info("📋 Fetching SELLER_CAMPAIGNS with JOINED filter...")
            try:
                seller_campaigns = retry_tiktok_api_call(
                    partner_api.get_campaigns,
                    campaign_type="SELLER_CAMPAIGNS",
                    query_type_filter="JOINED",
                    status=CampaignStatus.ONGOING
                )
                if seller_campaigns:
                    # Add campaign_type to each campaign for proper categorization
                    for campaign in seller_campaigns:
                        campaign['campaign_type'] = 'SELLER_CAMPAIGNS'
                    all_campaigns_data.extend(seller_campaigns)
                    logger.info(f"✅ Found {len(seller_campaigns)} SELLER_CAMPAIGNS")
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch SELLER_CAMPAIGNS: {e}")

            # 4. GS_SELLING_CAMPAIGNS with DEFAULT filter and ONGOING status
            logger.info("📋 Fetching GS_SELLING_CAMPAIGNS with DEFAULT filter...")
            try:
                gs_campaigns = retry_tiktok_api_call(
                    partner_api.get_campaigns,
                    campaign_type="GS_SELLING_CAMPAIGNS",
                    query_type_filter="DEFAULT",
                    status=CampaignStatus.ONGOING
                )
                if gs_campaigns:
                    # Add campaign_type to each campaign for proper categorization
                    for campaign in gs_campaigns:
                        campaign['campaign_type'] = 'GS_SELLING_CAMPAIGNS'
                    all_campaigns_data.extend(gs_campaigns)
                    logger.info(f"✅ Found {len(gs_campaigns)} GS_SELLING_CAMPAIGNS")
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch GS_SELLING_CAMPAIGNS: {e}")

        except CircuitBreakerError as cb_error:
            error_msg = f"Circuit breaker is open - TikTok API is temporarily unavailable: {str(cb_error)}"
            logger.error(f"🚨 {error_msg}")
            return {
                "status": "error",
                "error": error_msg,
                "circuit_breaker_open": True,
                "errors": [error_msg, "Existing data preserved due to circuit breaker protection"]
            }

        # Remove duplicate campaigns based on campaign ID
        if all_campaigns_data:
            seen_ids = set()
            unique_campaigns = []
            for campaign in all_campaigns_data:
                campaign_id = campaign.get('id')
                if campaign_id and campaign_id not in seen_ids:
                    seen_ids.add(campaign_id)
                    unique_campaigns.append(campaign)

            campaigns_data = unique_campaigns
            total_fetched = len(all_campaigns_data)
            duplicates_removed = total_fetched - len(campaigns_data)

            logger.info(f"🔍 Deduplication results:")
            logger.info(f"   • Total campaigns fetched: {total_fetched}")
            logger.info(f"   • Duplicates removed: {duplicates_removed}")
            logger.info(f"   • Unique campaigns: {len(campaigns_data)}")
        else:
            campaigns_data = []

        if not campaigns_data:
            logger.warning("⚠️ No campaigns returned from TikTok API - keeping existing data")
            return {
                "status": "completed",
                "campaigns_added": 0,
                "campaigns_removed": 0,
                "campaigns_updated": 0,
                "products_added": 0,
                "products_removed": 0,
                "errors": ["No campaigns returned from TikTok API - kept existing data"]
            }

        # Filter out CLOSED campaigns
        original_count = len(campaigns_data)
        campaigns_data = [campaign for campaign in campaigns_data if campaign.get('status') != 'CLOSED']
        filtered_count = len(campaigns_data)
        closed_count = original_count - filtered_count

        logger.info(f"📊 Campaign filtering results:")
        logger.info(f"   • Total campaigns fetched: {original_count}")
        logger.info(f"   • CLOSED campaigns filtered out: {closed_count}")
        logger.info(f"   • Active campaigns to process: {filtered_count}")

        # Step 3: Compare and identify changes
        logger.info("🔍 Step 3: Comparing campaigns to identify changes...")

        today_campaign_ids = set(campaign.get('id') for campaign in campaigns_data if campaign.get('id'))

        # Campaigns to remove (in DB but not in today's API response)
        campaigns_to_remove = existing_campaign_ids - today_campaign_ids

        # Campaigns to add (in today's API response but not in DB)
        campaigns_to_add = today_campaign_ids - existing_campaign_ids

        # Campaigns to update (in both)
        campaigns_to_update = existing_campaign_ids & today_campaign_ids

        logger.info(f"📊 Change analysis:")
        logger.info(f"   • Campaigns to remove: {len(campaigns_to_remove)}")
        logger.info(f"   • Campaigns to add: {len(campaigns_to_add)}")
        logger.info(f"   • Campaigns to update: {len(campaigns_to_update)}")

        # Step 4: Remove campaigns that are no longer available
        products_removed = 0
        campaigns_removed = 0

        if campaigns_to_remove:
            logger.info(f"🗑️ Step 4: Removing {len(campaigns_to_remove)} campaigns and their products...")

            for campaign_id in campaigns_to_remove:
                try:
                    # First, delete all products for this campaign
                    deleted_products = CampaignProduct.objects.filter(campaign_id=campaign_id).delete()
                    products_deleted_count = deleted_products[0] if deleted_products else 0
                    products_removed += products_deleted_count

                    # Then delete the campaign
                    Campaign.objects.filter(campaign_id=campaign_id).delete()
                    campaigns_removed += 1

                    logger.info(f"   ✅ Removed campaign {campaign_id} and {products_deleted_count} products")
                except Exception as e:
                    logger.error(f"   ❌ Failed to remove campaign {campaign_id}: {e}")

            logger.info(f"✅ Removed {campaigns_removed} campaigns and {products_removed} products")
        else:
            logger.info("✅ Step 4: No campaigns to remove")

        # Step 5: Add new campaigns (without products yet)
        campaigns_added = 0
        products_added = 0
        new_campaign_ids = []

        if campaigns_to_add:
            logger.info(f"➕ Step 5: Adding {len(campaigns_to_add)} new campaigns...")

            # Filter campaigns_data to only include new campaigns
            new_campaigns_data = [c for c in campaigns_data if c.get('id') in campaigns_to_add]

            # Save new campaigns using the service
            save_result = campaign_service.save_campaigns_from_api(
                campaigns_data=new_campaigns_data,
                campaign_type="MIXED"
            )
            campaigns_added = save_result.get('saved_count', 0)
            new_campaign_ids = list(campaigns_to_add)

            logger.info(f"✅ Added {campaigns_added} new campaigns")
        else:
            logger.info("✅ Step 5: No new campaigns to add")

        # Step 6: Update existing campaigns
        campaigns_updated = 0

        if campaigns_to_update:
            logger.info(f"� Step 6: Updating {len(campaigns_to_update)} existing campaigns...")

            # Filter campaigns_data to only include campaigns to update
            update_campaigns_data = [c for c in campaigns_data if c.get('id') in campaigns_to_update]

            # Update existing campaigns using the service
            update_result = campaign_service.save_campaigns_from_api(
                campaigns_data=update_campaigns_data,
                campaign_type="MIXED"
            )
            campaigns_updated = update_result.get('updated_count', 0)

            logger.info(f"✅ Updated {campaigns_updated} existing campaigns")
        else:
            logger.info("✅ Step 6: No campaigns to update")

        # Step 7: Clean up CLOSED campaigns and their products
        logger.info("🧹 Step 7: Cleaning up CLOSED campaigns...")
        closed_cleanup_result = campaign_product_service.cleanup_closed_campaigns(dry_run=False)
        closed_campaigns_deleted = closed_cleanup_result.get('campaigns_deleted', 0)

        # Also clean up products from CLOSED campaigns (in case there are orphaned products)
        closed_products_result = campaign_product_service.cleanup_closed_campaign_products(dry_run=False)
        closed_products_deleted = closed_products_result.get('products_deleted', 0)

        logger.info(f"✅ Cleaned up {closed_campaigns_deleted} CLOSED campaigns and {closed_products_deleted} products")

        # Step 8: Fetch products for new campaigns
        if new_campaign_ids:
            logger.info(f"📥 Step 8: Fetching products for {len(new_campaign_ids)} new campaigns...")
            products_result = campaign_product_service.fetch_and_save_campaign_products(new_campaign_ids)
            products_added = products_result.get('total_products_saved', 0) + products_result.get('total_products_updated', 0)
            logger.info(f"✅ Added {products_added} products for new campaigns")
        else:
            logger.info("✅ Step 8: No new campaigns - skipping product fetch")

        # Step 9: Update product counts for all campaigns
        logger.info("📊 Step 9: Updating product counts for all campaigns...")
        Campaign.update_all_product_counts()
        logger.info("✅ Product counts updated")

        # Prepare final result
        result = {
            "status": "completed",
            "campaigns_added": campaigns_added,
            "campaigns_removed": campaigns_removed,
            "campaigns_updated": campaigns_updated,
            "closed_campaigns_cleaned": closed_campaigns_deleted,
            "closed_products_cleaned": closed_products_deleted,
            "products_added": products_added,
            "products_removed": products_removed,
            "new_campaign_ids": new_campaign_ids,
            "removed_campaign_ids": list(campaigns_to_remove),
            "total_campaigns_in_db": Campaign.objects.count(),
            "total_products_in_db": CampaignProduct.objects.count(),
            "errors": []
        }

        logger.info(f"🎉 Daily incremental campaign sync completed successfully!")
        logger.info(f"📊 Summary:")
        logger.info(f"   • Campaigns added: {campaigns_added}")
        logger.info(f"   • Campaigns removed: {campaigns_removed}")
        logger.info(f"   • Campaigns updated: {campaigns_updated}")
        logger.info(f"   • CLOSED campaigns cleaned: {closed_campaigns_deleted}")
        logger.info(f"   • CLOSED products cleaned: {closed_products_deleted}")
        logger.info(f"   • Products added: {products_added}")
        logger.info(f"   • Products removed: {products_removed}")
        logger.info(f"   • Total campaigns in DB: {result['total_campaigns_in_db']}")
        logger.info(f"   • Total products in DB: {result['total_products_in_db']}")

        return result

    except Exception as e:
        error_msg = f"Failed to sync campaigns daily: {str(e)}"
        logger.error(f"❌ {error_msg}")
        import traceback
        logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

        return {
            "status": "error",
            "error": error_msg,
            "campaigns_added": 0,
            "campaigns_removed": 0,
            "campaigns_updated": 0,
            "closed_campaigns_cleaned": 0,
            "closed_products_cleaned": 0,
            "products_added": 0,
            "products_removed": 0,
            "errors": [error_msg]
        }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:sync_all_tiktok_data")
def sync_all_tiktok_data():
    """
    Comprehensive daily task to sync ALL TikTok data with sequence reset.
    This task syncs campaigns, campaign products, and showcase products.
    All tables are cleared and sequences reset to start IDs from 1.

    Order of operations:
    1. Clear all TikTok tables and reset sequences
    2. Sync ONGOING campaigns
    3. Sync campaign products for all campaigns
    4. Sync showcase products for all creators
    """
    logger.info("🚀 Starting comprehensive TikTok data sync with sequence reset")
    logger.info("🗑️ This will REPLACE ALL TikTok data with fresh data from APIs")

    try:
        # Step 1: Clear all TikTok tables and reset sequences
        logger.info("🗑️ Step 1: Clearing all TikTok tables and resetting sequences...")
        from utils.database_helpers import clear_and_reset_all_tiktok_tables
        deletion_stats = clear_and_reset_all_tiktok_tables()

        total_deleted = sum(deletion_stats.values())
        logger.info(f"✅ Cleared {total_deleted} total records from all TikTok tables")
        logger.info(f"📊 Deletion breakdown: {deletion_stats}")

        # Step 2: Sync campaigns and campaign products
        logger.info("📥 Step 2: Syncing campaigns and campaign products...")
        campaigns_result = sync_campaigns_and_products()

        # Step 3: Sync showcase products (use legacy mode since we cleared everything)
        logger.info("📦 Step 3: Syncing showcase products (legacy replace mode for full reset)...")
        showcase_result = sync_all_showcase_products(clear_all_first=True, use_upsert=False)

        # Prepare comprehensive result
        result = {
            "status": "completed",
            "total_records_deleted": total_deleted,
            "deletion_stats": deletion_stats,
            "campaigns_sync": campaigns_result,
            "showcase_sync": showcase_result,
            "summary": {
                "campaigns_saved": campaigns_result.get("campaigns_saved", 0),
                "campaign_products_saved": campaigns_result.get("campaign_products_saved", 0),
                "showcase_products_saved": showcase_result.get("total_products_saved", 0),
                "creators_processed": showcase_result.get("creators_processed", 0),
                "sequence_reset": True
            }
        }

        logger.info("🎉 Comprehensive TikTok data sync completed successfully!")
        logger.info(f"📊 Final Summary:")
        logger.info(f"   - Total records deleted: {total_deleted}")
        logger.info(f"   - Campaigns saved: {result['summary']['campaigns_saved']}")
        logger.info(f"   - Campaign products saved: {result['summary']['campaign_products_saved']}")
        logger.info(f"   - Showcase products saved: {result['summary']['showcase_products_saved']}")
        logger.info(f"   - Creators processed: {result['summary']['creators_processed']}")
        logger.info(f"   - All sequences reset: IDs start from 1")

        return result

    except Exception as e:
        error_msg = f"Failed to sync all TikTok data: {str(e)}"
        logger.error(f"❌ {error_msg}")
        import traceback
        logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

        return {
            "status": "error",
            "error": error_msg,
            "total_records_deleted": 0,
            "campaigns_saved": 0,
            "campaign_products_saved": 0,
            "showcase_products_saved": 0
        }


def _create_campaigns_backup():
    """
    Create an in-memory backup of existing campaigns and campaign products.

    Returns:
        dict: Backup data containing serialized campaigns and products
    """
    logger.info("💾 Creating backup of campaigns and campaign products...")

    try:
        # Get all existing campaigns and products
        campaigns = list(Campaign.objects.all())
        campaign_products = list(CampaignProduct.objects.all())

        # Serialize the data to JSON format for backup
        campaigns_data = []
        for campaign in campaigns:
            campaigns_data.append({
                'campaign_id': campaign.campaign_id,
                'name': campaign.name,
                'description': campaign.description,
                'campaign_type': campaign.campaign_type,
                'status': campaign.status,
                'campaign_start_time': campaign.campaign_start_time,
                'campaign_end_time': campaign.campaign_end_time,
                'created_at': campaign.created_at.isoformat() if campaign.created_at else None,
                'updated_at': campaign.updated_at.isoformat() if campaign.updated_at else None,
            })

        products_data = []
        for product in campaign_products:
            products_data.append({
                'product_id': product.product_id,
                'campaign_id': product.campaign_id,
                'name': product.name,
                'description': product.description,
                'category_id': product.category_id,
                'category_name': product.category_name,
                'shop_name': product.shop_name,
                'review_status': product.review_status,
                'is_available': product.is_available,
                'lowest_price_amount': product.lowest_price_amount,
                'lowest_price_currency': product.lowest_price_currency,
                'highest_price_amount': product.highest_price_amount,
                'highest_price_currency': product.highest_price_currency,
                'inventory': product.inventory,
                'product_sales': product.product_sales,
                'sample_quota': product.sample_quota,
                'total_commission_rate': product.total_commission_rate,
                'creator_commission_rate': product.creator_commission_rate,
                'partner_commission_rate': product.partner_commission_rate,
                'open_collaboration_commission_rate': product.open_collaboration_commission_rate,
                'created_at': product.created_at.isoformat() if product.created_at else None,
                'updated_at': product.updated_at.isoformat() if product.updated_at else None,
            })

        backup_data = {
            'campaigns': campaigns_data,
            'campaign_products': products_data,
            'campaigns_count': len(campaigns_data),
            'campaign_products_count': len(products_data),
        }

        logger.info(f"✅ Backup created: {len(campaigns_data)} campaigns, {len(products_data)} products")
        return backup_data

    except Exception as e:
        logger.error(f"❌ Failed to create backup: {str(e)}")
        return {
            'campaigns': [],
            'campaign_products': [],
            'campaigns_count': 0,
            'campaign_products_count': 0,
            'backup_error': str(e)
        }


def _restore_campaigns_backup(backup_data):
    """
    Restore campaigns and campaign products from backup data.

    Args:
        backup_data: Backup data created by _create_campaigns_backup()

    Returns:
        dict: Restore result with success status and counts
    """
    logger.info("🔄 Restoring campaigns and campaign products from backup...")

    try:
        from datetime import datetime

        campaigns_restored = 0
        products_restored = 0

        # Restore campaigns first
        for campaign_data in backup_data.get('campaigns', []):
            try:
                # Convert timestamp strings back to datetime objects
                created_at = None
                updated_at = None

                if campaign_data.get('created_at'):
                    created_at = datetime.fromisoformat(campaign_data['created_at'].replace('Z', '+00:00'))
                if campaign_data.get('updated_at'):
                    updated_at = datetime.fromisoformat(campaign_data['updated_at'].replace('Z', '+00:00'))

                Campaign.objects.create(
                    campaign_id=campaign_data['campaign_id'],
                    name=campaign_data['name'],
                    description=campaign_data.get('description'),
                    campaign_type=campaign_data.get('campaign_type'),
                    status=campaign_data.get('status'),
                    campaign_start_time=campaign_data.get('campaign_start_time'),
                    campaign_end_time=campaign_data.get('campaign_end_time'),
                    created_at=created_at,
                    updated_at=updated_at,
                )
                campaigns_restored += 1

            except Exception as campaign_error:
                logger.error(f"❌ Failed to restore campaign {campaign_data.get('campaign_id', 'UNKNOWN')}: {str(campaign_error)}")

        # Restore campaign products
        for product_data in backup_data.get('campaign_products', []):
            try:
                # Convert timestamp strings back to datetime objects
                created_at = None
                updated_at = None

                if product_data.get('created_at'):
                    created_at = datetime.fromisoformat(product_data['created_at'].replace('Z', '+00:00'))
                if product_data.get('updated_at'):
                    updated_at = datetime.fromisoformat(product_data['updated_at'].replace('Z', '+00:00'))

                CampaignProduct.objects.create(
                    product_id=product_data['product_id'],
                    campaign_id=product_data['campaign_id'],
                    name=product_data['name'],
                    description=product_data.get('description'),
                    category_id=product_data.get('category_id'),
                    category_name=product_data.get('category_name'),
                    shop_name=product_data.get('shop_name'),
                    review_status=product_data.get('review_status'),
                    is_available=product_data.get('is_available'),
                    lowest_price_amount=product_data.get('lowest_price_amount'),
                    lowest_price_currency=product_data.get('lowest_price_currency'),
                    highest_price_amount=product_data.get('highest_price_amount'),
                    highest_price_currency=product_data.get('highest_price_currency'),
                    inventory=product_data.get('inventory'),
                    product_sales=product_data.get('product_sales'),
                    sample_quota=product_data.get('sample_quota'),
                    total_commission_rate=product_data.get('total_commission_rate'),
                    creator_commission_rate=product_data.get('creator_commission_rate'),
                    partner_commission_rate=product_data.get('partner_commission_rate'),
                    open_collaboration_commission_rate=product_data.get('open_collaboration_commission_rate'),
                    created_at=created_at,
                    updated_at=updated_at,
                )
                products_restored += 1

            except Exception as product_error:
                logger.error(f"❌ Failed to restore product {product_data.get('product_id', 'UNKNOWN')}: {str(product_error)}")

        logger.info(f"✅ Backup restore completed: {campaigns_restored} campaigns, {products_restored} products")

        return {
            'success': True,
            'campaigns_restored': campaigns_restored,
            'products_restored': products_restored,
            'error': None
        }

    except Exception as e:
        error_msg = f"Failed to restore backup: {str(e)}"
        logger.error(f"❌ {error_msg}")
        import traceback
        logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

        return {
            'success': False,
            'campaigns_restored': 0,
            'products_restored': 0,
            'error': error_msg
        }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:sync_campaign_products_async")
def sync_campaign_products_async():
    """
    Asynchronous task to sync campaign products for all campaigns.
    This task can be triggered via API and runs in the background to avoid timeout issues.

    Returns task result that can be retrieved later.
    """
    logger.info("🚀 Starting asynchronous campaign products sync")

    try:
        # Initialize the campaign product service
        campaign_service = CampaignProductService()

        # Get all campaign IDs from database
        campaigns = Campaign.objects.all()
        campaign_ids = [str(campaign.campaign_id) for campaign in campaigns]

        logger.info(f"📋 Found {len(campaign_ids)} campaigns to sync")

        if not campaign_ids:
            logger.info("No campaigns found in database")
            return {
                "status": "completed",
                "total_campaigns": 0,
                "successful_campaigns": 0,
                "failed_campaigns": 0,
                "total_products_saved": 0,
                "total_products_updated": 0,
                "message": "No campaigns found in database"
            }

        # Perform the sync
        result = campaign_service.fetch_and_save_campaign_products(campaign_ids)

        # Add status and timestamp
        result["status"] = "completed"
        from django.utils import timezone
        result["completed_at"] = timezone.now().isoformat()

        logger.info(f"✅ Asynchronous campaign products sync completed: {result}")

        return result

    except Exception as e:
        logger.error(f"❌ Error during asynchronous campaign products sync: {str(e)}")
        import traceback
        logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
        return {
            "status": "error",
            "error": str(e),
            "total_campaigns": 0,
            "successful_campaigns": 0,
            "failed_campaigns": 0,
            "total_products_saved": 0,
            "total_products_updated": 0
        }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:collect_daily_metrics")
def collect_daily_metrics():
    """
    Daily task to collect and store system metrics for historical tracking.
    This task runs automatically after all other daily sync tasks complete.

    Collects:
    - Total Creators (TTCreator count)
    - Total Products Substituted (ShowcaseUpdate count)
    - Total Products in System (CampaignProduct count)
    - Average Products Per Creator
    - GMV Generated (sum of SampleProductMatch prices)
    """
    logger.info("📊 Starting daily metrics collection")

    from tiktok.services.daily_metrics import DailyMetricsService

    try:
        service = DailyMetricsService()
        result = service.collect_daily_metrics()

        if result['success']:
            logger.info(f"✅ Daily metrics collection completed successfully for {result['date']}")
            logger.info(f"📈 Metrics: {result['metrics']}")
            if result.get('growth'):
                logger.info(f"📊 Growth: {result['growth']}")

            return {
                "status": "completed",
                "date": str(result['date']),
                "metric_id": result['metric_id'],
                "metrics": result['metrics'],
                "growth": result.get('growth', {}),
                "message": "Daily metrics collected successfully"
            }
        else:
            logger.error(f"❌ Daily metrics collection failed: {result.get('error', 'Unknown error')}")
            return {
                "status": "error",
                "date": str(result['date']),
                "error": result.get('error', 'Unknown error'),
                "message": "Daily metrics collection failed"
            }

    except Exception as e:
        logger.error(f"❌ Unexpected error during daily metrics collection: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "message": "Unexpected error during daily metrics collection"
        }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:send_weekly_report_dms")
def send_weekly_report_dms():
    """
    Weekly task to send performance report DMs to all creators.
    This task runs automatically every Sunday at GMT+0 09:00 AM.

    Includes:
    - Weekly total showcase update count
    - Weekly GMV generated
    """
    logger.info("📊 Starting weekly report DM task")

    from services.creator_dm_service import CreatorDMService

    try:
        dm_service = CreatorDMService()
        results = dm_service.send_weekly_report_to_creators()

        logger.info(f"✅ Weekly report DMs completed:")
        logger.info(f"   👥 Creators messaged: {results['creators_messaged']}")
        logger.info(f"   📤 DMs sent: {results['dms_sent']}")
        logger.info(f"   ⏳ DMs queued: {results['dms_queued']}")
        logger.info(f"   ❌ DMs failed: {results['dms_failed']}")

        return {
            "status": "completed",
            "creators_messaged": results['creators_messaged'],
            "dms_sent": results['dms_sent'],
            "dms_queued": results['dms_queued'],
            "dms_failed": results['dms_failed'],
            "batch_id": results['batch_id'],
            "week_start": results['week_start'],
            "week_end": results['week_end']
        }

    except Exception as e:
        logger.error(f"❌ Error sending weekly report DMs: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "message": "Failed to send weekly report DMs"
        }
