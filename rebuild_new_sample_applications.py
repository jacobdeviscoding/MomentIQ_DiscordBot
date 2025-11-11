#!/usr/bin/env python3
"""
Script to rebuild NewSampleApplication table with correct commission rates.

This script:
1. Removes today's new sample applications from NewSampleApplication table
2. Gets new sample applications from SampleApplication table (already synced)
3. Gets commission rates from ShowcaseProduct table (already synced)
4. Saves them to NewSampleApplication table with correct commission rates

Usage:
    python rebuild_new_sample_applications.py
    python rebuild_new_sample_applications.py --dry-run  # Preview only
    python rebuild_new_sample_applications.py --creator-id <discord_id>  # Specific creator
"""

import os
import sys
import django
import argparse
from datetime import datetime, date
from typing import Dict, List

# Setup Django
sys.path.append('server/src')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.db import transaction
from tiktok.models import TTCreator
from tiktok.tables.sample_applications import SampleApplication, NewSampleApplication
from tiktok.tables.showcase_products import ShowcaseProduct
from tiktok.services.showcase_products import ShowcaseProductService
from core.logger import logger

def get_commission_rates_for_creator(discord_id: str) -> Dict[str, int]:
    """Get commission rates from ShowcaseProduct table for a creator."""
    try:
        showcase_service = ShowcaseProductService()
        commission_rates = showcase_service.get_commission_rates_map_for_creator(discord_id)
        
        logger.info(f"📊 Found commission rates for {len(commission_rates)} products (creator: {discord_id})")
        return commission_rates
    except Exception as e:
        logger.error(f"❌ Error getting commission rates for {discord_id}: {e}")
        return {}

def get_todays_sample_applications(discord_id: str = None) -> List[SampleApplication]:
    """Get today's sample applications from SampleApplication table."""
    today = date.today()

    query = SampleApplication.objects.filter(created_at__date=today)
    if discord_id:
        query = query.filter(creator__discord_id__discord_id=discord_id)

    applications = list(query.select_related('creator__discord_id'))
    logger.info(f"🔍 Found {len(applications)} sample applications from today")
    return applications

def remove_todays_new_sample_applications(discord_id: str = None, dry_run: bool = False):
    """Remove today's entries from NewSampleApplication table."""
    today = date.today()

    query = NewSampleApplication.objects.filter(detected_at__date=today)
    if discord_id:
        query = query.filter(creator__discord_id__discord_id=discord_id)

    count = query.count()

    if dry_run:
        logger.info(f"🔍 DRY RUN: Would remove {count} entries from NewSampleApplication table")
        return count

    if count > 0:
        deleted_count, _ = query.delete()
        logger.info(f"🗑️ Removed {deleted_count} entries from NewSampleApplication table")
        return deleted_count
    else:
        logger.info("📝 No entries to remove from NewSampleApplication table")
        return 0

def rebuild_new_sample_applications(discord_id: str = None, dry_run: bool = False):
    """Main function to rebuild NewSampleApplication table."""
    
    logger.info("🚀 Starting NewSampleApplication table rebuild...")
    logger.info("=" * 60)
    
    if dry_run:
        logger.info("🔍 DRY RUN MODE: No changes will be made")
    
    # Step 1: Remove today's entries from NewSampleApplication table
    logger.info("📝 Step 1: Removing today's entries from NewSampleApplication table...")
    removed_count = remove_todays_new_sample_applications(discord_id, dry_run)
    
    # Step 2: Get today's sample applications
    logger.info("📝 Step 2: Getting today's sample applications...")
    sample_applications = get_todays_sample_applications(discord_id)
    
    if not sample_applications:
        logger.info("✅ No sample applications found for today. Nothing to rebuild.")
        return {
            "status": "completed",
            "removed_count": removed_count,
            "processed_count": 0,
            "created_count": 0,
            "creators_processed": 0
        }
    
    # Group by creator
    creators_apps = {}
    for app in sample_applications:
        creator_discord_id = app.creator.discord_id.discord_id
        if creator_discord_id not in creators_apps:
            creators_apps[creator_discord_id] = []
        creators_apps[creator_discord_id].append(app)
    
    logger.info(f"📊 Found applications for {len(creators_apps)} creators")
    
    # Step 3: Process each creator
    logger.info("📝 Step 3: Processing each creator...")
    
    total_processed = 0
    total_created = 0
    successful_creators = 0
    failed_creators = []
    
    for creator_discord_id, apps in creators_apps.items():
        try:
            logger.info(f"👤 Processing creator {creator_discord_id} ({len(apps)} applications)...")
            
            # Get creator object
            try:
                creator = TTCreator.objects.get(discord_id__discord_id=creator_discord_id)
            except TTCreator.DoesNotExist:
                logger.error(f"❌ Creator not found for Discord ID: {creator_discord_id}")
                failed_creators.append({
                    "discord_id": creator_discord_id,
                    "error": "Creator not found"
                })
                continue
            
            # Get commission rates for this creator
            commission_rates = get_commission_rates_for_creator(creator_discord_id)
            
            if not commission_rates:
                logger.warning(f"⚠️ No commission rates found for creator {creator.username}")
            
            # Process each application
            created_for_creator = 0
            
            for app in apps:
                total_processed += 1
                
                # Get commission rate for this product
                commission_rate = commission_rates.get(str(app.sample_product_id))
                
                if commission_rate:
                    logger.debug(f"💰 Found commission rate {commission_rate} for product {app.sample_product_id}")
                else:
                    logger.warning(f"⚠️ No commission rate found for product {app.sample_product_id}")
                
                if not dry_run:
                    # Create NewSampleApplication entry
                    _, created = NewSampleApplication.objects.get_or_create(
                        creator=creator,
                        sample_application_id=app.sample_application_id,
                        defaults={
                            'discord_id': creator_discord_id,
                            'sample_product_id': app.sample_product_id,
                            'sku_id': getattr(app, 'sku_id', ''),
                            'product_title': getattr(app, 'product_title', ''),
                            'status': getattr(app, 'status', ''),
                            'sku_sale_property_value_names': getattr(app, 'sku_sale_property_value_names', []),
                            'commission_rate': commission_rate,
                            'sync_run_id': f"rebuild_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                            'sample_application_record': app,
                        }
                    )
                    
                    if created:
                        total_created += 1
                        created_for_creator += 1
                        logger.debug(f"✅ Created NewSampleApplication for app {app.sample_application_id}")
                    else:
                        logger.debug(f"📝 NewSampleApplication already exists for app {app.sample_application_id}")
                else:
                    # Dry run - just count
                    total_created += 1
                    created_for_creator += 1
            
            successful_creators += 1
            logger.info(f"✅ Processed creator {creator.username}: {created_for_creator} new entries created")
            
        except Exception as e:
            logger.error(f"❌ Error processing creator {creator_discord_id}: {e}")
            failed_creators.append({
                "discord_id": creator_discord_id,
                "error": str(e)
            })
    
    # Summary
    logger.info("=" * 60)
    logger.info("🎉 NewSampleApplication table rebuild completed!")
    logger.info(f"📊 Summary:")
    logger.info(f"   - Removed entries: {removed_count}")
    logger.info(f"   - Applications processed: {total_processed}")
    logger.info(f"   - New entries created: {total_created}")
    logger.info(f"   - Creators processed: {successful_creators}")
    
    if failed_creators:
        logger.warning(f"⚠️ {len(failed_creators)} creators failed:")
        for failed in failed_creators:
            logger.warning(f"   - {failed['discord_id']}: {failed['error']}")
    
    return {
        "status": "completed",
        "removed_count": removed_count,
        "processed_count": total_processed,
        "created_count": total_created,
        "creators_processed": successful_creators,
        "failed_creators": failed_creators
    }

def main():
    parser = argparse.ArgumentParser(description='Rebuild NewSampleApplication table with correct commission rates')
    parser.add_argument('--dry-run', action='store_true', help='Preview changes without making them')
    parser.add_argument('--creator-id', type=str, help='Process only specific creator (Discord ID)')
    
    args = parser.parse_args()
    
    print("🔧 NewSampleApplication Table Rebuild Script")
    print("=" * 50)
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if args.dry_run:
        print("🔍 DRY RUN MODE: No changes will be made")
    
    if args.creator_id:
        print(f"👤 Processing only creator: {args.creator_id}")
    else:
        print("👥 Processing all creators")
    
    print()
    
    try:
        result = rebuild_new_sample_applications(
            discord_id=args.creator_id,
            dry_run=args.dry_run
        )
        
        print()
        print("✅ Script completed successfully!")
        print(f"📊 Final result: {result}")
        
    except Exception as e:
        print(f"❌ Script failed: {e}")
        sys.exit(1)
    
    print(f"\n⏰ Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    main()
