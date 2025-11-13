#!/usr/bin/env python3
"""
Quick fix script to add the calculated_commission_rate column and populate it.
This script can be run to immediately fix the database column issue.
"""

import os
import sys
import django
from django.db import connection
import math

# Setup Django
sys.path.append('/app')  # Add the app directory to Python path
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.prod')
django.setup()

from tiktok.models import CampaignProduct


def add_column_if_not_exists():
    """Add the calculated_commission_rate column if it doesn't exist."""
    with connection.cursor() as cursor:
        # Check if column exists
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'tiktok_campaign_products' 
            AND column_name = 'calculated_commission_rate'
        """)
        
        if not cursor.fetchone():
            print("📊 Adding calculated_commission_rate column...")
            
            # Add the column
            cursor.execute("""
                ALTER TABLE tiktok_campaign_products 
                ADD COLUMN calculated_commission_rate INTEGER NULL
            """)
            
            # Add comment
            cursor.execute("""
                COMMENT ON COLUMN tiktok_campaign_products.calculated_commission_rate IS 
                'Calculated commission rate using formula: (partner_rate - open_collab_rate) * 0.75 + open_collab_rate'
            """)
            
            print("✅ Column added successfully!")
            return True
        else:
            print("✅ Column already exists!")
            return False


def calculate_commission_rate(partner_rate: int, open_collab_rate: int, multiplier: float = 0.75) -> int:
    """Calculate commission rate using the formula."""
    if not partner_rate or not open_collab_rate:
        return None
        
    # Convert to percentage values
    open_rate = open_collab_rate / 100  # 15.00
    partner_rate_pct = partner_rate / 100  # 20.00
    
    # If open collaboration rate is bigger than partner rate, use partner rate
    if open_rate > partner_rate_pct:
        return partner_rate
        
    # Apply the formula: (partner - open) * multiplier + open
    calculated_rate = (partner_rate_pct - open_rate) * multiplier + open_rate

    # Round up and convert back to integer format
    rounded_rate = math.ceil(calculated_rate)

    # CRITICAL FIX: Ensure calculated rate never exceeds partner rate
    # This prevents cases where rounding causes calculated rate > partner rate
    if rounded_rate > partner_rate_pct:
        rounded_rate = partner_rate_pct

    return int(rounded_rate * 100)  # Convert back to integer format (19 → 1900)


def populate_calculated_rates():
    """Populate the calculated commission rates for existing products."""
    print("🔄 Populating calculated commission rates...")
    
    # Get products that need calculation
    products = CampaignProduct.objects.filter(
        partner_commission_rate__isnull=False,
        open_collaboration_commission_rate__isnull=False,
        calculated_commission_rate__isnull=True
    )
    
    total_products = products.count()
    updated_count = 0
    
    print(f"📊 Found {total_products} products to update")
    
    if total_products == 0:
        print("✅ No products need updating!")
        return
    
    # Process in batches
    batch_size = 100
    for i in range(0, total_products, batch_size):
        batch = products[i:i + batch_size]
        
        for product in batch:
            calculated_rate = calculate_commission_rate(
                product.partner_commission_rate,
                product.open_collaboration_commission_rate
            )
            
            if calculated_rate is not None:
                product.calculated_commission_rate = calculated_rate
                product.save(update_fields=['calculated_commission_rate'])
                updated_count += 1
        
        # Progress update
        progress = min(i + batch_size, total_products)
        print(f"📈 Progress: {progress}/{total_products} products processed")
    
    print(f"✅ Updated {updated_count} products successfully!")


def show_sample_results():
    """Show some sample results."""
    print("\n📋 Sample Results:")
    
    products = CampaignProduct.objects.filter(
        calculated_commission_rate__isnull=False
    )[:5]
    
    for product in products:
        open_pct = product.open_collaboration_commission_rate / 100 if product.open_collaboration_commission_rate else 0
        partner_pct = product.partner_commission_rate / 100 if product.partner_commission_rate else 0
        calc_pct = product.calculated_commission_rate / 100 if product.calculated_commission_rate else 0
        
        print(f"  📦 {product.name[:40]}...")
        print(f"      Rates: {open_pct:.0f}/{partner_pct:.0f} → {calc_pct:.0f}%")


def main():
    """Main function to fix the commission rate column issue."""
    print("🚀 Starting Commission Rate Column Fix")
    print("=" * 50)
    
    try:
        # Step 1: Add column if needed
        column_added = add_column_if_not_exists()
        
        # Step 2: Populate calculated rates
        populate_calculated_rates()
        
        # Step 3: Show sample results
        show_sample_results()
        
        print("\n" + "=" * 50)
        print("✅ Commission Rate Column Fix Completed Successfully!")
        
        # Show final statistics
        total_products = CampaignProduct.objects.count()
        products_with_calculated = CampaignProduct.objects.filter(
            calculated_commission_rate__isnull=False
        ).count()
        
        print(f"📊 Final Statistics:")
        print(f"   Total products: {total_products}")
        print(f"   Products with calculated rates: {products_with_calculated}")
        
        if total_products > 0:
            success_rate = (products_with_calculated / total_products) * 100
            print(f"   Success rate: {success_rate:.1f}%")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
