#!/usr/bin/env python3
"""
Backfill main images for existing ShowcaseUpdate records.
This script fetches main images from ShowcaseProduct records and updates ShowcaseUpdate records.
"""

import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
django.setup()

from tiktok.models import ShowcaseUpdate, ShowcaseProduct
from core.logger import logger


def backfill_main_images():
    """Backfill main images for ShowcaseUpdate records that don't have them."""
    
    print("🔄 Starting main image backfill for ShowcaseUpdate records...")
    print("=" * 60)
    
    # Get ShowcaseUpdate records without main images
    updates_without_images = ShowcaseUpdate.objects.filter(
        main_image__isnull=True
    ).select_related('sample_product_match')
    
    total_updates = updates_without_images.count()
    print(f"📊 Found {total_updates} ShowcaseUpdate records without main images")
    
    if total_updates == 0:
        print("✅ All ShowcaseUpdate records already have main images!")
        return
    
    updated_count = 0
    not_found_count = 0
    error_count = 0
    
    for i, update in enumerate(updates_without_images, 1):
        try:
            print(f"\n🔄 Processing {i}/{total_updates}: {update.creator} - {update.product_id}")
            
            # Try to find matching ShowcaseProduct
            showcase_product = ShowcaseProduct.objects.filter(
                discord_id=update.discord_id,
                product_id=update.product_id
            ).first()
            
            if showcase_product and showcase_product.main_image:
                # Update the ShowcaseUpdate record
                update.main_image = showcase_product.main_image
                update.save(update_fields=['main_image'])
                
                updated_count += 1
                print(f"✅ Updated with image: {showcase_product.main_image[:50]}...")
                
            else:
                not_found_count += 1
                if showcase_product:
                    print(f"⚠️ ShowcaseProduct found but no main_image")
                else:
                    print(f"⚠️ No matching ShowcaseProduct found")
                
        except Exception as e:
            error_count += 1
            print(f"❌ Error processing update {update.id}: {e}")
            logger.error(f"Error backfilling main image for ShowcaseUpdate {update.id}: {e}")
    
    print("\n" + "=" * 60)
    print("📊 Backfill Summary:")
    print(f"   Total processed: {total_updates}")
    print(f"   ✅ Successfully updated: {updated_count}")
    print(f"   ⚠️ No image found: {not_found_count}")
    print(f"   ❌ Errors: {error_count}")
    print("=" * 60)
    
    if updated_count > 0:
        print(f"🎉 Successfully backfilled {updated_count} ShowcaseUpdate records with main images!")
    
    return {
        'total_processed': total_updates,
        'updated_count': updated_count,
        'not_found_count': not_found_count,
        'error_count': error_count
    }


def show_sample_data():
    """Show sample data to verify the backfill worked."""
    
    print("\n🔍 Sample ShowcaseUpdate records with main images:")
    print("-" * 50)
    
    updates_with_images = ShowcaseUpdate.objects.filter(
        main_image__isnull=False
    ).order_by('-created_at')[:5]
    
    for update in updates_with_images:
        print(f"📦 {update.creator} - {update.product_name[:30]}...")
        print(f"   🔗 Product ID: {update.product_id}")
        print(f"   🖼️ Image: {update.main_image[:60]}...")
        print(f"   📊 Commission: {update.old_commission_rate/100:.2f}% → {update.new_commission_rate/100:.2f}%")
        print()


if __name__ == "__main__":
    try:
        result = backfill_main_images()
        show_sample_data()
        
        print("\n💡 Next steps:")
        print("1. Run migrations: python manage.py migrate tiktok")
        print("2. Test Discord notifications to see images")
        print("3. Verify new ShowcaseUpdate records automatically get main images")
        
    except Exception as e:
        print(f"❌ Script failed: {e}")
        logger.error(f"Backfill script failed: {e}")
        sys.exit(1)
