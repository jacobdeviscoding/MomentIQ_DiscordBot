#!/usr/bin/env python
"""
Demo script showing how the new ShowcaseProduct functionality works.

This script demonstrates:
1. Syncing showcase products for a creator
2. Looking up commission rates from the database
3. Updating sample applications with correct commission rates

Usage:
    python showcase_products_demo.py <discord_id>
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.services.showcase_products import ShowcaseProductService
from tiktok.services.sample_applications import SampleApplicationService
from tiktok.models import TTCreator, ShowcaseProduct, NewSampleApplication
from core.logger import logger


def demo_showcase_products_sync(discord_id: str):
    """
    Demonstrate the showcase products sync functionality.
    
    Args:
        discord_id: Discord ID of the creator to sync
    """
    print(f"\n🚀 Starting ShowcaseProduct Demo for Discord ID: {discord_id}")
    print("=" * 60)
    
    try:
        # Check if creator exists
        creator = TTCreator.objects.get(discord_id=discord_id)
        print(f"✅ Found creator: {creator.username}")
        
        # Initialize services
        showcase_service = ShowcaseProductService()
        sample_service = SampleApplicationService()
        
        # Step 1: Sync showcase products
        print(f"\n📦 Step 1: Syncing showcase products...")
        sync_result = showcase_service.sync_showcase_products_for_creator(discord_id)
        
        if sync_result['success']:
            print(f"✅ Showcase products synced successfully!")
            print(f"   - Created: {sync_result['saved_count']} products")
            print(f"   - Updated: {sync_result['updated_count']} products")
            print(f"   - Total from API: {sync_result['total_from_api']} products")
        else:
            print(f"❌ Showcase products sync failed: {sync_result['message']}")
            return
        
        # Step 2: Display synced showcase products
        print(f"\n📋 Step 2: Displaying synced showcase products...")
        showcase_products = showcase_service.get_showcase_products_for_creator(discord_id)
        
        if showcase_products:
            print(f"Found {len(showcase_products)} showcase products:")
            for i, product in enumerate(showcase_products[:5], 1):  # Show first 5
                commission_pct = product.commission_rate_percentage or 0
                print(f"   {i}. Product ID: {product.product_id}")
                print(f"      Commission: {product.commission_rate} ({commission_pct:.2f}%)")
                print(f"      Collaboration ID: {product.collaboration_id}")
                print(f"      Creator: {product.creator.username}")
                print()
        else:
            print("   No showcase products found.")
        
        # Step 3: Demonstrate commission rate lookup
        print(f"\n💰 Step 3: Testing commission rate lookup...")
        commission_rates_map = showcase_service.get_commission_rates_map_for_creator(discord_id)
        
        print(f"Commission rates map contains {len(commission_rates_map)} products:")
        for product_id, rate in list(commission_rates_map.items())[:3]:  # Show first 3
            print(f"   Product {product_id}: {rate} ({rate/100:.2f}%)")
        
        # Step 4: Show how sample applications would use this data
        print(f"\n🔄 Step 4: Testing sample application commission lookup...")
        sample_commission_rates = sample_service._get_commission_rates_for_creator(discord_id)
        
        print(f"Sample application service found {len(sample_commission_rates)} commission rates:")
        for product_id, rate in list(sample_commission_rates.items())[:3]:  # Show first 3
            print(f"   Product {product_id}: {rate} ({rate/100:.2f}%)")
        
        # Step 5: Show existing new sample applications that could be updated
        print(f"\n📝 Step 5: Checking existing new sample applications...")
        new_sample_apps = NewSampleApplication.objects.filter(
            creator=creator,
            commission_rate__isnull=True  # Apps without commission rates
        )[:5]
        
        if new_sample_apps:
            print(f"Found {new_sample_apps.count()} new sample applications without commission rates:")
            for app in new_sample_apps:
                # Look up commission rate for this product
                commission_rate = commission_rates_map.get(app.sample_product_id)
                status = "✅ Found" if commission_rate else "❌ Not found"
                print(f"   App ID: {app.sample_application_id}")
                print(f"   Product ID: {app.sample_product_id}")
                print(f"   Commission rate lookup: {status}")
                if commission_rate:
                    print(f"   Commission rate: {commission_rate} ({commission_rate/100:.2f}%)")
                print()
        else:
            print("   No new sample applications without commission rates found.")
        
        print(f"\n🎉 Demo completed successfully!")
        print("=" * 60)
        
    except TTCreator.DoesNotExist:
        print(f"❌ Creator not found for Discord ID: {discord_id}")
        print("   Make sure the creator is authenticated with TikTok first.")
    except Exception as e:
        print(f"❌ Error during demo: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Main function to run the demo."""
    if len(sys.argv) != 2:
        print("Usage: python showcase_products_demo.py <discord_id>")
        print("Example: python showcase_products_demo.py 123456789")
        sys.exit(1)
    
    discord_id = sys.argv[1]
    demo_showcase_products_sync(discord_id)


if __name__ == '__main__':
    main()
