from celery import shared_task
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
from utils.api_retry import retry_tiktok_api_call, CircuitBreakerError


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:daily_sample_workflow")
def daily_sample_workflow():
    """
    Master task that runs the ENTIRE daily workflow SEQUENTIALLY.

    This task runs ALL daily tasks in order, waiting for each to complete:
    1. sync_all_showcase_products - Gets commission rates from TikTok (needed first)
    2. sync_all_sample_applications - Syncs all sample applications (takes 5+ hours)
    3. sync_campaigns_daily - Syncs campaigns and products (needs fresh sample data)
    4. match_sample_products - Creates SampleProductMatch records
    5. generate_affiliate_links - Generates affiliate links for better commissions
    6. replace_showcase_products - Replaces showcase products with higher commissions
    7. collect_daily_metrics - Collects system-wide daily metrics
    8. update_creator_metrics - Updates per-creator metrics (GMV, products substituted)

    Schedule: 00:00 GMT+0 (starts the entire workflow at midnight)

    Tasks are called DIRECTLY (not via Celery chain) to ensure true sequential execution.
    """
    from worker.update_creator_metrics import update_creator_metrics as update_creator_metrics_func

    results = {}
    errors = []

    try:
        # Step 1: sync_all_showcase_products
        try:
            results["sync_all_showcase_products"] = sync_all_showcase_products()
        except Exception as e:
            logger.error(f"❌ Step 1 failed (sync_all_showcase_products): {str(e)}")
            errors.append(f"sync_all_showcase_products: {str(e)}")

        # Step 2: sync_all_sample_applications
        try:
            results["sync_all_sample_applications"] = sync_all_sample_applications()
        except Exception as e:
            logger.error(f"❌ Step 2 failed (sync_all_sample_applications): {str(e)}")
            errors.append(f"sync_all_sample_applications: {str(e)}")

        # Step 3: sync_campaigns_daily
        try:
            results["sync_campaigns_daily"] = sync_campaigns_daily()
        except Exception as e:
            logger.error(f"❌ Step 3 failed (sync_campaigns_daily): {str(e)}")
            errors.append(f"sync_campaigns_daily: {str(e)}")

        # Step 4: match_sample_products
        try:
            results["match_sample_products"] = match_sample_products()
        except Exception as e:
            logger.error(f"❌ Step 4 failed (match_sample_products): {str(e)}")
            errors.append(f"match_sample_products: {str(e)}")

        # Step 5: generate_affiliate_links
        try:
            results["generate_affiliate_links"] = generate_affiliate_links()
        except Exception as e:
            logger.error(f"❌ Step 5 failed (generate_affiliate_links): {str(e)}")
            errors.append(f"generate_affiliate_links: {str(e)}")

        # Step 6: replace_showcase_products
        try:
            results["replace_showcase_products"] = replace_showcase_products()
        except Exception as e:
            logger.error(f"❌ Step 6 failed (replace_showcase_products): {str(e)}")
            errors.append(f"replace_showcase_products: {str(e)}")

        # Step 7: collect_daily_metrics
        try:
            results["collect_daily_metrics"] = collect_daily_metrics()
        except Exception as e:
            logger.error(f"❌ Step 7 failed (collect_daily_metrics): {str(e)}")
            errors.append(f"collect_daily_metrics: {str(e)}")

        # Step 8: update_creator_metrics
        try:
            results["update_creator_metrics"] = update_creator_metrics_func()
        except Exception as e:
            logger.error(f"❌ Step 8 failed (update_creator_metrics): {str(e)}")
            errors.append(f"update_creator_metrics: {str(e)}")

        return {
            "status": "completed" if not errors else "completed_with_errors",
            "message": f"Daily workflow completed ({8 - len(errors)}/8 tasks succeeded)",
            "results": results,
            "errors": errors
        }

    except Exception as e:
        error_msg = f"Failed to run daily workflow: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return {
            "status": "error",
            "error": error_msg,
            "results": results,
            "errors": errors
        }


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:sync_all_sample_applications")
def sync_all_sample_applications():
    """
    Daily task to sync sample applications for all TikTok creators.
    This task runs automatically at GMT+0 00:00 AM every day.
    """
    creator_api = CreatorAPI()
    sample_app_service = SampleApplicationService()

    # Get all TikTok creators with valid User records
    creators = TTCreator.objects.select_related('discord_id').filter(discord_id__isnull=False)
    total_creators = creators.count()

    if total_creators == 0:
        return {"status": "completed", "creators_processed": 0, "total_applications": 0}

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
                continue

            # Add to processed set
            processed_discord_ids.add(discord_id)

            # STEP 1: Sync showcase products first to get commission rates
            try:
                from tiktok.services.showcase_products import ShowcaseProductService
                showcase_service = ShowcaseProductService()
                showcase_result = showcase_service.sync_showcase_products_for_creator(discord_id)

                if not showcase_result['success']:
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

            total_applications_synced += saved_count

        except Exception as e:
            logger.error(f"Failed to sync sample applications for creator {creator.username} (Discord ID: {discord_id}): {e}")
            failed_creators.append({
                "username": creator.username,
                "discord_id": discord_id,
                "error": str(e)
            })
            continue

    if failed_creators:
        logger.warning(f"Failed to sync {len(failed_creators)} creators: {failed_creators}")

    success_rate = (processed_creators / total_creators) * 100 if total_creators > 0 else 0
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
    if not use_upsert and clear_all_first:
        from utils.database_helpers import clear_and_reset_showcase_products
        clear_and_reset_showcase_products()

    # Get all TikTok creators with valid User records
    creators = TTCreator.objects.select_related('discord_id').filter(discord_id__isnull=False)
    total_creators = creators.count()

    if total_creators == 0:
        return {"status": "completed", "creators_processed": 0, "total_products": 0}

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
                continue

            # Add to processed set
            processed_discord_ids.add(discord_id)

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

                total_products_saved += saved_count
                total_products_updated += updated_count
            else:
                failed_creators.append(creator.username)
                logger.error(f"❌ Failed to sync showcase products for {creator.username}: {showcase_result.get('message', 'Unknown error')}")

        except Exception as e:
            failed_creators.append(creator.username)
            logger.error(f"❌ Error processing creator {creator.username}: {e}")
            continue

    # Calculate success rate
    success_rate = (processed_creators / len(processed_discord_ids)) * 100 if processed_discord_ids else 0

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
    try:
        # Initialize the matching service
        matching_service = SampleProductMatchingService()

        # Run the matching process
        result = matching_service.match_new_sample_applications()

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

    🚀 OPTIMIZATION: If a CampaignProduct already has an affiliate_link, we reuse it
    instead of making an API call. This significantly reduces TikTok API calls.
    """
    try:
        affiliate_service = AffiliateLinkService()
        result = affiliate_service.generate_links_for_better_commissions()

        return {
            "status": "completed",
            "links_generated": result.get("links_generated", 0),
            "links_reused_from_campaign": result.get("links_reused_from_campaign", 0),  # 🚀 Skipped API calls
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
    try:
        affiliate_service = AffiliateLinkService()
        result = affiliate_service.replace_showcase_products_with_better_commissions()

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
    try:
        # Initialize services
        partner_api = PartnerAPI()
        campaign_service = CampaignService()
        campaign_product_service = CampaignProductService()

        # Step 1: Create backup of existing data before any changes
        backup_data = _create_campaigns_backup()

        campaigns_count = backup_data['campaigns_count']
        campaign_products_count = backup_data['campaign_products_count']

        # Step 2: Test API connectivity BEFORE deleting any data
        try:
            all_campaigns_data = []

            # 1. EXCLUSIVE_TIKTOK_SHOP campaigns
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

            # 2. MY_CAMPAIGNS with ONGOING status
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
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch MY_CAMPAIGNS: {e}")

            # 3. SELLER_CAMPAIGNS with JOINED filter and ONGOING status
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
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch SELLER_CAMPAIGNS: {e}")

            # 4. GS_SELLING_CAMPAIGNS with DEFAULT filter and ONGOING status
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

            # Step 3: API is working, now safe to remove existing data
            from utils.database_helpers import clear_and_reset_tables
            deletion_stats = clear_and_reset_tables(CampaignProduct, Campaign)
            actual_campaigns_deleted = deletion_stats.get('tiktok_campaigns', 0)
            actual_products_deleted = deletion_stats.get('tiktok_campaign_products', 0)

            # Step 4: Save campaigns to database using the service
            save_result = campaign_service.save_campaigns_from_api(
                campaigns_data=campaigns_data,
                campaign_type="MIXED"  # Mixed campaign types from multiple sources
            )

            # Step 5: Fetch and save campaign products using the service directly
            # Use the CampaignProductService directly to sync all campaign products
            products_result = campaign_product_service.fetch_and_save_all_campaign_products()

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

            # Check if we already deleted data and need to restore backup
            current_campaigns_count = Campaign.objects.count()
            current_products_count = CampaignProduct.objects.count()

            if current_campaigns_count == 0 and current_products_count == 0 and (campaigns_count > 0 or campaign_products_count > 0):
                logger.warning("🚨 Data was deleted but API failed - attempting to restore from backup...")
                restore_result = _restore_campaigns_backup(backup_data)

                if restore_result['success']:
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
    try:
        # Initialize services
        partner_api = PartnerAPI()
        campaign_service = CampaignService()
        campaign_product_service = CampaignProductService()

        # Step 1: Get existing campaign IDs from database
        existing_campaign_ids = set(Campaign.objects.values_list('campaign_id', flat=True))

        # Step 2: Fetch today's campaigns from TikTok API
        all_campaigns_data = []

        try:
            # 1. EXCLUSIVE_TIKTOK_SHOP campaigns
            exclusive_campaigns = retry_tiktok_api_call(
                partner_api.get_campaigns,
                campaign_type="EXCLUSIVE_TIKTOK_SHOP",
                query_type_filter="JOINED",
                status="UNSPECIFIED"
            )
            if exclusive_campaigns:
                for campaign in exclusive_campaigns:
                    campaign['campaign_type'] = 'EXCLUSIVE_TIKTOK_SHOP'
                all_campaigns_data.extend(exclusive_campaigns)

            # 2. MY_CAMPAIGNS with ONGOING status
            try:
                from integration.tiktok import CampaignStatus
                my_campaigns = retry_tiktok_api_call(
                    partner_api.get_campaigns,
                    campaign_type="MY_CAMPAIGNS",
                    query_type_filter="DEFAULT",
                    status=CampaignStatus.ONGOING
                )
                if my_campaigns:
                    for campaign in my_campaigns:
                        campaign['campaign_type'] = 'MY_CAMPAIGNS'
                    all_campaigns_data.extend(my_campaigns)
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch MY_CAMPAIGNS: {e}")

            # 3. SELLER_CAMPAIGNS with JOINED filter and ONGOING status
            try:
                seller_campaigns = retry_tiktok_api_call(
                    partner_api.get_campaigns,
                    campaign_type="SELLER_CAMPAIGNS",
                    query_type_filter="JOINED",
                    status=CampaignStatus.ONGOING
                )
                if seller_campaigns:
                    for campaign in seller_campaigns:
                        campaign['campaign_type'] = 'SELLER_CAMPAIGNS'
                    all_campaigns_data.extend(seller_campaigns)
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch SELLER_CAMPAIGNS: {e}")

            # 4. GS_SELLING_CAMPAIGNS with DEFAULT filter and ONGOING status
            try:
                gs_campaigns = retry_tiktok_api_call(
                    partner_api.get_campaigns,
                    campaign_type="GS_SELLING_CAMPAIGNS",
                    query_type_filter="DEFAULT",
                    status=CampaignStatus.ONGOING
                )
                if gs_campaigns:
                    for campaign in gs_campaigns:
                        campaign['campaign_type'] = 'GS_SELLING_CAMPAIGNS'
                    all_campaigns_data.extend(gs_campaigns)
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
        campaigns_data = [campaign for campaign in campaigns_data if campaign.get('status') != 'CLOSED']

        # Step 3: Compare and identify changes
        today_campaign_ids = set(campaign.get('id') for campaign in campaigns_data if campaign.get('id'))

        # Campaigns to remove (in DB but not in today's API response)
        campaigns_to_remove = existing_campaign_ids - today_campaign_ids

        # Campaigns to add (in today's API response but not in DB)
        campaigns_to_add = today_campaign_ids - existing_campaign_ids

        # Campaigns to update (in both)
        campaigns_to_update = existing_campaign_ids & today_campaign_ids

        # Step 4: Remove campaigns that are no longer available
        products_removed = 0
        campaigns_removed = 0

        if campaigns_to_remove:
            for campaign_id in campaigns_to_remove:
                try:
                    # First, delete all products for this campaign
                    deleted_products = CampaignProduct.objects.filter(campaign_id=campaign_id).delete()
                    products_deleted_count = deleted_products[0] if deleted_products else 0
                    products_removed += products_deleted_count

                    # Then delete the campaign
                    Campaign.objects.filter(campaign_id=campaign_id).delete()
                    campaigns_removed += 1
                except Exception as e:
                    logger.error(f"❌ Failed to remove campaign {campaign_id}: {e}")

        # Step 5: Add new campaigns (without products yet)
        campaigns_added = 0
        products_added = 0
        new_campaign_ids = []

        if campaigns_to_add:
            # Filter campaigns_data to only include new campaigns
            new_campaigns_data = [c for c in campaigns_data if c.get('id') in campaigns_to_add]

            # Save new campaigns using the service
            save_result = campaign_service.save_campaigns_from_api(
                campaigns_data=new_campaigns_data,
                campaign_type="MIXED"
            )
            campaigns_added = save_result.get('saved_count', 0)
            new_campaign_ids = list(campaigns_to_add)

        # Step 6: Update existing campaigns
        campaigns_updated = 0

        if campaigns_to_update:
            # Filter campaigns_data to only include campaigns to update
            update_campaigns_data = [c for c in campaigns_data if c.get('id') in campaigns_to_update]

            # Update existing campaigns using the service
            update_result = campaign_service.save_campaigns_from_api(
                campaigns_data=update_campaigns_data,
                campaign_type="MIXED"
            )
            campaigns_updated = update_result.get('updated_count', 0)

        # Step 7: Clean up CLOSED campaigns and their products
        closed_cleanup_result = campaign_product_service.cleanup_closed_campaigns(dry_run=False)
        closed_campaigns_deleted = closed_cleanup_result.get('campaigns_deleted', 0)

        # Also clean up products from CLOSED campaigns (in case there are orphaned products)
        closed_products_result = campaign_product_service.cleanup_closed_campaign_products(dry_run=False)
        closed_products_deleted = closed_products_result.get('products_deleted', 0)

        # Step 8: Fetch products for new campaigns
        if new_campaign_ids:
            products_result = campaign_product_service.fetch_and_save_campaign_products(new_campaign_ids)
            products_added = products_result.get('total_products_saved', 0) + products_result.get('total_products_updated', 0)

        # Step 9: Update product counts for all campaigns
        Campaign.update_all_product_counts()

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
    try:
        # Step 1: Clear all TikTok tables and reset sequences
        from utils.database_helpers import clear_and_reset_all_tiktok_tables
        deletion_stats = clear_and_reset_all_tiktok_tables()

        total_deleted = sum(deletion_stats.values())

        # Step 2: Sync campaigns and campaign products
        campaigns_result = sync_campaigns_and_products()

        # Step 3: Sync showcase products (use legacy mode since we cleared everything)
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
    try:
        # Initialize the campaign product service
        campaign_service = CampaignProductService()

        # Get all campaign IDs from database
        campaigns = Campaign.objects.all()
        campaign_ids = [str(campaign.campaign_id) for campaign in campaigns]

        if not campaign_ids:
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
    from tiktok.services.daily_metrics import DailyMetricsService

    try:
        service = DailyMetricsService()
        result = service.collect_daily_metrics()

        if result['success']:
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
    from services.creator_dm_service import CreatorDMService

    try:
        dm_service = CreatorDMService()
        results = dm_service.send_weekly_report_to_creators()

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



@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:populate_campaign_product_affiliate_links")
def populate_campaign_product_affiliate_links(
    batch_size: int = 100,
    delay_seconds: float = 1.0,
    max_products: int = 100,
    skip_copy_existing: bool = False
):
    """
    Populate affiliate_link field on CampaignProduct table.

    Strategy:
    1. First, copy existing links from AffiliateLink table (fast, no API calls)
    2. Then, generate new links for products without affiliate links (with delays)

    Args:
        batch_size: Number of products to process in each batch (for logging)
        delay_seconds: Delay between API calls to avoid rate limiting
        max_products: Maximum number of products to generate links for (default: 100)
        skip_copy_existing: Skip step 1 (copying from existing links) - use after first run

    Returns:
        Dict with statistics about the operation

    Usage:
        # First run - copy existing links + generate 100 new
        populate_campaign_product_affiliate_links(max_products=100)

        # Subsequent runs - just generate new links (skip copying)
        populate_campaign_product_affiliate_links(max_products=100, skip_copy_existing=True)

        # Generate 500 at a time
        populate_campaign_product_affiliate_links(max_products=500, skip_copy_existing=True)
    """
    import time
    from django.utils import timezone
    from tiktok.tables.campaign_products import CampaignProduct
    from tiktok.tables.affiliate_links import AffiliateLink
    from integration.tiktok import PartnerAPI

    start_time = timezone.now()
    stats = {
        "copied_from_existing": 0,
        "generated_new": 0,
        "failed": 0,
        "skipped": 0,
        "total_processed": 0,
        "total_remaining": 0,
        "errors": []
    }

    logger.info(f"🔗 Starting affiliate link population (max_products={max_products}, delay={delay_seconds}s)")

    try:
        # Step 1: Copy existing affiliate links from AffiliateLink table (FAST - no API calls)
        if not skip_copy_existing:
            logger.info("📋 Step 1: Copying existing affiliate links from AffiliateLink table...")

            # Get all existing affiliate links with product_id mapping
            existing_links = AffiliateLink.objects.filter(
                link_status='ACTIVE'
            ).values('product_id', 'affiliate_link')

            # Create a map: product_id -> affiliate_link
            link_map = {}
            for link in existing_links:
                if link['product_id'] not in link_map:
                    link_map[link['product_id']] = link['affiliate_link']

            logger.info(f"📦 Found {len(link_map)} existing affiliate links")

            # Update campaign products that have matching affiliate links
            products_with_links = CampaignProduct.objects.filter(
                product_id__in=link_map.keys(),
                affiliate_link__isnull=True  # Only update if not already set
            )

            for product in products_with_links:
                if product.product_id in link_map:
                    product.affiliate_link = link_map[product.product_id]
                    product.affiliate_link_generated_at = timezone.now()
                    product.save(update_fields=['affiliate_link', 'affiliate_link_generated_at'])
                    stats["copied_from_existing"] += 1

            logger.info(f"✅ Copied {stats['copied_from_existing']} affiliate links from existing records")
        else:
            logger.info("⏭️ Skipping Step 1 (copy existing links)")

        # Step 2: Generate new affiliate links for products without links
        logger.info("🔧 Step 2: Generating new affiliate links for remaining products...")

        # Get products without affiliate links (only APPROVED products)
        # Skip products that have already failed (affiliate_link_failed_at is set)
        products_without_links = CampaignProduct.objects.filter(
            affiliate_link__isnull=True,
            affiliate_link_failed_at__isnull=True,  # Skip previously failed products
            review_status='APPROVED',
            is_available=True
        ).order_by('created_at')

        # Count total remaining BEFORE limiting
        total_remaining = products_without_links.count()
        stats["total_remaining"] = total_remaining
        logger.info(f"📊 Total products without affiliate links: {total_remaining:,}")

        if max_products:
            products_without_links = products_without_links[:max_products]

        total_to_generate = min(max_products or total_remaining, total_remaining)
        logger.info(f"🎯 Will process {total_to_generate} products in this batch")

        if total_to_generate == 0:
            logger.info("✅ All products already have affiliate links!")
            stats["total_processed"] = stats["copied_from_existing"]
            return stats

        # Initialize Partner API
        partner_api = PartnerAPI()

        # Process in batches
        processed = 0
        for product in products_without_links:
            try:
                # Generate affiliate link using the calculated commission rate
                commission_rate = product.calculated_commission_rate
                if not commission_rate:
                    commission_rate = product.open_collaboration_commission_rate

                if not commission_rate:
                    stats["skipped"] += 1
                    logger.debug(f"⏭️ Skipping {product.product_id} - no commission rate")
                    continue

                # Convert to percentage (e.g., 1500 -> 15)
                commission_rate_pct = commission_rate

                logger.info(f"🔗 [{processed + 1}/{total_to_generate}] Generating link for {product.product_id} @ {commission_rate_pct}%")

                # Call TikTok API to generate affiliate link
                result = partner_api.generate_affiliate_link(
                    campaign_id=product.campaign_id,
                    product_id=product.product_id,
                    creator_commission_rate=commission_rate_pct
                )

                if result and 'affiliate_link' in result:
                    product.affiliate_link = result['affiliate_link']
                    product.affiliate_link_generated_at = timezone.now()
                    product.save(update_fields=['affiliate_link', 'affiliate_link_generated_at'])
                    stats["generated_new"] += 1
                    logger.info(f"✅ Generated affiliate link for {product.product_id}")
                else:
                    stats["failed"] += 1
                    error_msg = f"No affiliate_link in response for {product.product_id}"
                    stats["errors"].append(error_msg)
                    logger.warning(f"⚠️ {error_msg}")

                processed += 1

                # Add delay to avoid rate limiting
                if delay_seconds > 0:
                    time.sleep(delay_seconds)

            except Exception as e:
                stats["failed"] += 1
                error_msg = str(e)
                stats["errors"].append(f"{product.product_id}: {error_msg}")
                logger.error(f"❌ Failed to generate link for {product.product_id}: {error_msg}")

                # Save the error so we don't retry this product
                product.affiliate_link_error = error_msg[:500]  # Truncate to 500 chars
                product.affiliate_link_failed_at = timezone.now()
                product.save(update_fields=['affiliate_link_error', 'affiliate_link_failed_at'])

                # Still add delay even on error
                if delay_seconds > 0:
                    time.sleep(delay_seconds)

        stats["total_processed"] = stats["copied_from_existing"] + stats["generated_new"] + stats["failed"] + stats["skipped"]

        # Re-count remaining after processing (exclude failed products)
        remaining_after = CampaignProduct.objects.filter(
            affiliate_link__isnull=True,
            affiliate_link_failed_at__isnull=True,  # Exclude failed products
            review_status='APPROVED',
            is_available=True
        ).count()
        stats["remaining_after"] = remaining_after

        processing_time = (timezone.now() - start_time).total_seconds()
        stats["processing_time_seconds"] = processing_time

        logger.info(f"🎉 Affiliate link population batch complete!")
        logger.info(f"📊 Stats: Copied={stats['copied_from_existing']}, Generated={stats['generated_new']}, Failed={stats['failed']}, Skipped={stats['skipped']}")
        logger.info(f"📦 Remaining products without links: {remaining_after:,}")
        logger.info(f"⏱️ Processing time: {processing_time:.1f}s")

        return stats

    except Exception as e:
        logger.error(f"❌ Error in populate_campaign_product_affiliate_links: {str(e)}")
        stats["errors"].append(str(e))
        return stats


def update_product_gmv_growth(
    max_products: int = 100,
    delay_seconds: float = 1.0,
    force_update: bool = False
) -> Dict[str, Any]:
    """
    Update GMV growth percentage for campaign products.

    Makes 2 API calls per product:
    1. Current month GMV
    2. Previous month GMV
    Then calculates: (current - previous) / previous * 100

    Args:
        max_products: Maximum products to process in this batch (default: 100)
        delay_seconds: Delay between API calls to avoid rate limiting (default: 1.0)
        force_update: If True, update all products regardless of last update time

    Returns:
        Dict with processing statistics
    """
    from django.utils import timezone
    from django.db import models
    from datetime import datetime, timedelta
    from decimal import Decimal
    import time
    import calendar

    start_time = timezone.now()
    stats = {
        "total_processed": 0,
        "updated": 0,
        "skipped": 0,
        "failed": 0,
        "errors": [],
        "remaining_after": 0,
    }

    try:
        logger.info("=" * 60)
        logger.info("📊 Starting Product GMV Growth Update")
        logger.info("=" * 60)

        # Calculate date ranges for current and previous month
        today = timezone.now().date()

        # Current month: 1st of current month to 1st of next month
        current_month_start = today.replace(day=1)

        # Previous month: 1st of previous month to 1st of current month
        if current_month_start.month == 1:
            previous_month_start = current_month_start.replace(year=current_month_start.year - 1, month=12)
        else:
            previous_month_start = current_month_start.replace(month=current_month_start.month - 1)

        # Next month for end date
        if current_month_start.month == 12:
            next_month_start = current_month_start.replace(year=current_month_start.year + 1, month=1)
        else:
            next_month_start = current_month_start.replace(month=current_month_start.month + 1)

        current_month_start_str = current_month_start.strftime("%Y-%m-%d")
        current_month_end_str = next_month_start.strftime("%Y-%m-%d")
        previous_month_start_str = previous_month_start.strftime("%Y-%m-%d")
        previous_month_end_str = current_month_start_str

        logger.info(f"📅 Current month: {current_month_start_str} to {current_month_end_str}")
        logger.info(f"📅 Previous month: {previous_month_start_str} to {previous_month_end_str}")

        # Get products to update
        # Priority: products never updated, then oldest updated first
        products_query = CampaignProduct.objects.filter(
            review_status='APPROVED',
            is_available=True,
        )

        if not force_update:
            # Only update products not updated this month
            month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            products_query = products_query.filter(
                models.Q(gmv_last_updated_at__isnull=True) |
                models.Q(gmv_last_updated_at__lt=month_start)
            )

        # Order: never updated first, then by oldest update
        products_query = products_query.order_by(
            models.F('gmv_last_updated_at').asc(nulls_first=True)
        )

        total_to_update = products_query.count()
        stats["total_remaining"] = total_to_update
        logger.info(f"📦 Total products needing GMV update: {total_to_update:,}")

        if total_to_update == 0:
            logger.info("✅ All products have been updated this month!")
            return stats

        # Limit to max_products
        products = list(products_query[:max_products])
        logger.info(f"🎯 Will process {len(products)} products in this batch")

        # Initialize Seller API (has permission to access analytics)
        from integration.tiktok import SellerAPI
        seller_api = SellerAPI()

        for idx, product in enumerate(products):
            try:
                logger.info(f"📊 [{idx + 1}/{len(products)}] Processing {product.product_id} - {product.name[:30]}...")

                # Get current month GMV
                current_result = seller_api.get_product_performance(
                    product_id=product.product_id,
                    start_date=current_month_start_str,
                    end_date=current_month_end_str
                )

                # Add delay between API calls
                if delay_seconds > 0:
                    time.sleep(delay_seconds)

                # Get previous month GMV
                previous_result = seller_api.get_product_performance(
                    product_id=product.product_id,
                    start_date=previous_month_start_str,
                    end_date=previous_month_end_str
                )

                # Update product with GMV data
                if current_result and current_result.get('gmv_amount'):
                    product.current_month_gmv = Decimal(current_result['gmv_amount'])
                    product.current_month_gmv_currency = current_result.get('gmv_currency')
                else:
                    product.current_month_gmv = Decimal('0.00')
                    product.current_month_gmv_currency = None

                if previous_result and previous_result.get('gmv_amount'):
                    product.previous_month_gmv = Decimal(previous_result['gmv_amount'])
                    product.previous_month_gmv_currency = previous_result.get('gmv_currency')
                else:
                    product.previous_month_gmv = Decimal('0.00')
                    product.previous_month_gmv_currency = None

                # Calculate growth percentage
                product.monthly_gmv_growth_percentage = product.calculate_gmv_growth()
                product.gmv_last_updated_at = timezone.now()

                product.save(update_fields=[
                    'current_month_gmv',
                    'current_month_gmv_currency',
                    'previous_month_gmv',
                    'previous_month_gmv_currency',
                    'monthly_gmv_growth_percentage',
                    'gmv_last_updated_at'
                ])

                stats["updated"] += 1
                logger.info(
                    f"✅ Updated {product.product_id}: "
                    f"Current={product.current_month_gmv}, "
                    f"Previous={product.previous_month_gmv}, "
                    f"Growth={product.monthly_gmv_growth_percentage}%"
                )

                # Add delay between products
                if delay_seconds > 0:
                    time.sleep(delay_seconds)

            except Exception as e:
                stats["failed"] += 1
                error_msg = str(e)
                stats["errors"].append(f"{product.product_id}: {error_msg}")
                logger.error(f"❌ Failed to update GMV for {product.product_id}: {error_msg}")

                # Still add delay even on error
                if delay_seconds > 0:
                    time.sleep(delay_seconds)

        stats["total_processed"] = stats["updated"] + stats["failed"] + stats["skipped"]

        # Count remaining
        remaining_query = CampaignProduct.objects.filter(
            review_status='APPROVED',
            is_available=True,
        )
        month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        remaining_query = remaining_query.filter(
            models.Q(gmv_last_updated_at__isnull=True) |
            models.Q(gmv_last_updated_at__lt=month_start)
        )
        stats["remaining_after"] = remaining_query.count()

        processing_time = (timezone.now() - start_time).total_seconds()
        stats["processing_time_seconds"] = processing_time

        logger.info("=" * 60)
        logger.info("🎉 Product GMV Growth Update Complete!")
        logger.info(f"📊 Stats: Updated={stats['updated']}, Failed={stats['failed']}, Skipped={stats['skipped']}")
        logger.info(f"📦 Remaining products: {stats['remaining_after']:,}")
        logger.info(f"⏱️ Processing time: {processing_time:.1f}s")
        logger.info("=" * 60)

        return stats

    except Exception as e:
        logger.error(f"❌ Error in update_product_gmv_growth: {str(e)}")
        stats["errors"].append(str(e))
        return stats
