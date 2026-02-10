#!/usr/bin/env python3
"""
One-time migration script to copy all SampleApplication records to NewSampleApplication table.
This allows us to test the matching system with historical data that has commission rates.
"""

import os
import sys
import django
from pathlib import Path
from datetime import datetime

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from django.db import transaction
from django.utils import timezone
from tiktok.models import TTCreator, ShowcaseProduct
from tiktok.tables.sample_applications import SampleApplication, NewSampleApplication
from core.logger import logger


def get_commission_rate_for_product(sample_product_id, creator):
    """
    Try to get commission rate for a product from showcase products.
    If not found, return a default rate.
    """
    try:
        # Try to find the product in creator's showcase
        showcase_product = ShowcaseProduct.objects.filter(
            creator=creator,
            product_id=sample_product_id
        ).first()
        
        if showcase_product and showcase_product.commission_rate:
            return showcase_product.commission_rate
        
        # If not found in showcase, try any showcase product from this creator as reference
        any_showcase = ShowcaseProduct.objects.filter(
            creator=creator,
            commission_rate__isnull=False
        ).first()
        
        if any_showcase:
            return any_showcase.commission_rate
        
        # Default commission rate (5% = 500)
        return 500
        
    except Exception as e:
        logger.warning(f"Error getting commission rate: {e}")
        return 500  # Default 5%


def get_discord_id_from_creator(creator):
    """Get Discord ID from creator."""
    try:
        if creator and hasattr(creator, 'discord_id'):
            if hasattr(creator.discord_id, 'discord_id'):
                # TTCreator.discord_id is a OneToOneField to User
                return str(creator.discord_id.discord_id)
            else:
                return str(creator.discord_id)
        return None
    except Exception as e:
        logger.warning(f"Error getting Discord ID: {e}")
        return None


def migrate_sample_applications():
    """
    Migrate all SampleApplication records to NewSampleApplication table.
    """
    print("🔄 Starting migration: SampleApplication → NewSampleApplication")
    print("=" * 70)
    
    # Get counts
    sample_count = SampleApplication.objects.count()
    new_sample_count = NewSampleApplication.objects.count()
    
    print(f"📦 Current SampleApplication records: {sample_count}")
    print(f"📦 Current NewSampleApplication records: {new_sample_count}")
    
    if sample_count == 0:
        print("⚠️ No sample applications to migrate")
        return
    
    # Get all sample applications
    sample_apps = SampleApplication.objects.select_related('creator').all()
    
    migrated_count = 0
    skipped_count = 0
    error_count = 0
    
    print(f"\n🔄 Processing {sample_count} sample applications...")
    
    for i, sample_app in enumerate(sample_apps, 1):
        try:
            if i % 100 == 0:
                print(f"🔄 Processing {i}/{sample_count}...")
            
            # Get Discord ID
            discord_id = get_discord_id_from_creator(sample_app.creator)
            if not discord_id:
                print(f"⚠️ Skipping sample app {sample_app.id} - no Discord ID")
                skipped_count += 1
                continue
            
            # Check if already exists in NewSampleApplication
            existing = NewSampleApplication.objects.filter(
                creator=sample_app.creator,
                sample_application_id=sample_app.sample_application_id
            ).first()
            
            if existing:
                print(f"⚠️ Skipping sample app {sample_app.sample_application_id} - already exists in NewSampleApplication")
                skipped_count += 1
                continue
            
            # Get commission rate
            commission_rate = get_commission_rate_for_product(
                sample_app.sample_product_id, 
                sample_app.creator
            )
            
            # Create NewSampleApplication record
            with transaction.atomic():
                new_sample_app = NewSampleApplication.objects.create(
                    creator=sample_app.creator,
                    discord_id=discord_id,
                    sample_application_id=sample_app.sample_application_id,
                    sample_product_id=sample_app.sample_product_id,
                    sku_id=sample_app.sku_id,
                    product_title="",  # Not available in SampleApplication
                    status=sample_app.status,
                    sku_sale_property_value_names=sample_app.sku_sale_property_value_names,
                    commission_rate=commission_rate,
                    sync_run_id=f"migration_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    sample_application_record=sample_app
                )
                
                migrated_count += 1
                
                if i <= 5:  # Show details for first 5
                    print(f"✅ Migrated: {sample_app.sample_application_id}")
                    print(f"   Creator: {sample_app.creator.username}")
                    print(f"   Discord ID: {discord_id}")
                    print(f"   Product ID: {sample_app.sample_product_id}")
                    print(f"   Commission: {commission_rate/100:.2f}%")
                    print()
        
        except Exception as e:
            print(f"❌ Error migrating sample app {sample_app.id}: {e}")
            error_count += 1
    
    print(f"\n📊 Migration Results:")
    print(f"   ✅ Successfully migrated: {migrated_count}")
    print(f"   ⚠️ Skipped (already exists/no Discord ID): {skipped_count}")
    print(f"   ❌ Errors: {error_count}")
    print(f"   📦 Total processed: {sample_count}")
    
    # Verify final counts
    final_new_sample_count = NewSampleApplication.objects.count()
    print(f"\n📊 Final NewSampleApplication count: {final_new_sample_count}")
    print(f"📊 Added: {final_new_sample_count - new_sample_count}")
    
    print(f"\n✅ Migration completed!")
    print(f"💡 You can now run the matching system with NewSampleApplication data")
    print(f"💡 Use cleanup_migrated_samples.py to remove migrated records when done")


if __name__ == "__main__":
    try:
        migrate_sample_applications()
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()
