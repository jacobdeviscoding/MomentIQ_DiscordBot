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
def sync_all_showcase_products(clear_all_first=True):
    """
    Daily task to sync showcase products for all TikTok creators.
    This task gets product IDs and commission rates from TikTok showcase products API.

    Args:
        clear_all_first (bool): If True, clears all showcase products and resets sequence before syncing.
                               If False, uses per-creator deletion (preserves IDs but may be slower).
    """
    logger.info("🚀 Starting daily sync of showcase products for all creators")
    logger.info("🗑️ This will REPLACE all existing showcase products with fresh data from TikTok API")

    # Option 1: Clear all showcase products at once and reset sequence (faster, resets IDs)
    if clear_all_first:
        logger.info("🔄 Using bulk clear with sequence reset (IDs will start from 1)")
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
    total_products_synced = 0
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
            # Skip deletion if we already cleared all products in bulk
            showcase_result = showcase_service.sync_showcase_products_for_creator(
                discord_id,
                skip_deletion=clear_all_first
            )

            if showcase_result['success']:
                processed_creators += 1
                saved_count = showcase_result.get('saved_count', 0)
                removed_count = showcase_result.get('removed_count', 0)
                total_from_api = showcase_result.get('total_from_api', 0)

                total_products_synced += saved_count

                logger.info(f"✅ Successfully synced showcase products for {creator.username}: {saved_count} new products created (replaced {removed_count} old products), {total_from_api} total from API")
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
    logger.info(f"   - Total creators found: {total_creators}")
    logger.info(f"   - Unique Discord IDs: {len(processed_discord_ids)}")
    logger.info(f"   - Successfully processed: {processed_creators}")
    logger.info(f"   - Failed: {len(failed_creators)}")
    logger.info(f"   - Skipped duplicates: {skipped_duplicates}")
    logger.info(f"   - Success rate: {success_rate:.1f}%")
    logger.info(f"   - Total products synced: {total_products_synced}")

    if failed_creators:
        logger.warning(f"⚠️ Failed creators: {failed_creators}")

    return {
        "status": "completed",
        "creators_processed": processed_creators,
        "total_creators": total_creators,
        "total_products": total_products_synced,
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


@shared_task(serializer="json", name=f"{CeleryQueue.DEFAULT}:sync_campaigns_and_products")
def sync_campaigns_and_products():
    """
    Daily task to refresh campaigns and campaign products.
    This task removes old data and fetches fresh data using the existing API endpoints.
    Runs automatically as part of the daily workflow.

    Uses:
    - POST /v1/tiktok/partner/campaigns/ with status="ONGOING" for campaigns
    - POST /v1/tiktok/partner/campaigns/products/sync-all/ for campaign products
    """
    logger.info("🚀 Starting daily sync of campaigns and campaign products")
    logger.info("🗑️ This will REPLACE all existing campaigns and products with fresh data from TikTok API")

    try:
        # Initialize services
        partner_api = PartnerAPI()
        campaign_service = CampaignService()
        campaign_product_service = CampaignProductService()

        # Step 1: Remove all existing campaigns and campaign products with sequence reset
        logger.info("🗑️ Step 1: Removing all existing campaigns and campaign products...")

        # Option A: Use the database helper utility (recommended)
        from utils.database_helpers import clear_and_reset_tables
        deletion_stats = clear_and_reset_tables(CampaignProduct, Campaign)
        campaign_products_count = deletion_stats.get('tiktok_campaign_products', 0)
        campaigns_count = deletion_stats.get('tiktok_campaigns', 0)

        logger.info(f"✅ Cleared {campaign_products_count} campaign products and {campaigns_count} campaigns")
        logger.info("✅ Auto-increment sequences reset - new records will start from ID 1")

        # Step 2: Fetch fresh ONGOING campaigns using the Partner API directly
        logger.info("📥 Step 2: Fetching fresh ONGOING campaigns from TikTok API...")

        try:
            from integration.tiktok import CampaignStatus

            # Use the Partner API directly to get ONGOING campaigns
            campaigns_data = partner_api.get_campaigns(
                campaign_type="MY_CAMPAIGNS",
                query_type_filter="DEFAULT",
                status=CampaignStatus.ONGOING  # Only get ONGOING campaigns as specified
            )

            if not campaigns_data:
                logger.warning("⚠️ No ONGOING campaigns returned from TikTok API")
                return {
                    "status": "completed",
                    "campaigns_deleted": campaigns_count,
                    "campaign_products_deleted": campaign_products_count,
                    "campaigns_fetched": 0,
                    "campaigns_saved": 0,
                    "campaign_products_saved": 0,
                    "errors": ["No ONGOING campaigns returned from TikTok API"]
                }

            logger.info(f"📊 Fetched {len(campaigns_data)} ONGOING campaigns from TikTok API")

            # Step 3: Save campaigns to database using the service
            logger.info("💾 Step 3: Saving ONGOING campaigns to database...")

            save_result = campaign_service.save_campaigns_from_api(
                campaigns_data=campaigns_data,
                campaign_type="MY_CAMPAIGNS"
            )

            logger.info(f"✅ Campaign save result: {save_result.get('saved_count', 0)} saved, {save_result.get('updated_count', 0)} updated")

            # Step 4: Fetch and save campaign products using the service directly
            logger.info("📥 Step 4: Fetching and saving campaign products...")

            # Use the CampaignProductService directly to sync all campaign products
            products_result = campaign_product_service.fetch_and_save_all_campaign_products()

            logger.info(f"✅ Campaign products result: {products_result.get('total_products_saved', 0)} saved, {products_result.get('total_products_updated', 0)} updated")

            # Prepare final result
            result = {
                "status": "completed",
                "campaigns_deleted": campaigns_count,
                "campaign_products_deleted": campaign_products_count,
                "campaigns_fetched": len(campaigns_data),
                "campaigns_saved": save_result.get('saved_count', 0),
                "campaigns_updated": save_result.get('updated_count', 0),
                "campaigns_skipped": save_result.get('skipped_count', 0),
                "campaign_products_saved": products_result.get('total_products_saved', 0),
                "campaign_products_updated": products_result.get('total_products_updated', 0),
                "successful_campaigns": products_result.get('successful_campaigns', 0),
                "failed_campaigns": products_result.get('failed_campaigns', 0),
                "errors": save_result.get('errors', []) + products_result.get('errors', [])
            }

            logger.info(f"🎉 Daily campaigns and products sync completed successfully!")
            logger.info(f"📊 Summary: Deleted {campaigns_count} campaigns + {campaign_products_count} products, "
                       f"Saved {save_result.get('saved_count', 0)} campaigns + {products_result.get('total_products_saved', 0)} products")

            return result

        except Exception as api_error:
            error_msg = f"Failed to fetch campaigns/products from TikTok API: {str(api_error)}"
            logger.error(f"❌ {error_msg}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")

            return {
                "status": "error",
                "campaigns_deleted": campaigns_count,
                "campaign_products_deleted": campaign_products_count,
                "campaigns_fetched": 0,
                "campaigns_saved": 0,
                "campaign_products_saved": 0,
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

        # Step 3: Sync showcase products (skip individual deletion since we cleared all)
        logger.info("📦 Step 3: Syncing showcase products...")
        showcase_result = sync_all_showcase_products(clear_all_first=True)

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
                "showcase_products_saved": showcase_result.get("total_products", 0),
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
