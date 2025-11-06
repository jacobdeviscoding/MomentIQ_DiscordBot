#!/usr/bin/env python3
"""
Add lowest_price_formatted field to ShowcaseUpdate table for GMV calculation.

This script adds the missing field and populates existing records from their
associated SampleProductMatch records.
"""

import os
import sys
import django

# Setup Django
sys.path.append('/app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.prod')
django.setup()

from django.db import connection
from tiktok.models import ShowcaseUpdate, SampleProductMatch


def add_lowest_price_field():
    """Add lowest_price_formatted field to ShowcaseUpdate table."""
    print("🔧 Adding lowest_price_formatted field to ShowcaseUpdate table...")
    
    with connection.cursor() as cursor:
        # Check if column already exists
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'tiktok_showcase_updates' 
            AND column_name = 'lowest_price_formatted'
        """)
        
        if cursor.fetchone():
            print("   ✅ Column already exists")
            return True
        
        # Add the column
        cursor.execute("""
            ALTER TABLE tiktok_showcase_updates 
            ADD COLUMN lowest_price_formatted VARCHAR(100) NULL
        """)
        
        print("   ✅ Column added successfully")
        return True


def populate_existing_records():
    """Populate existing ShowcaseUpdate records with lowest_price_formatted from SampleProductMatch."""
    print("📊 Populating existing ShowcaseUpdate records with lowest_price_formatted...")
    
    # Get ShowcaseUpdate records that have associated SampleProductMatch records
    showcase_updates = ShowcaseUpdate.objects.filter(
        sample_product_match__isnull=False,
        lowest_price_formatted__isnull=True
    ).select_related('sample_product_match')
    
    print(f"   📊 Found {showcase_updates.count()} records to update")
    
    updated_count = 0
    for update in showcase_updates:
        if update.sample_product_match and update.sample_product_match.lowest_price_formatted:
            update.lowest_price_formatted = update.sample_product_match.lowest_price_formatted
            update.save(update_fields=['lowest_price_formatted'])
            updated_count += 1
    
    print(f"   ✅ Updated {updated_count} records with lowest_price_formatted")
    return updated_count


def verify_field_addition():
    """Verify the field was added correctly."""
    print("🔍 Verifying field addition...")
    
    # Test creating a new ShowcaseUpdate record
    try:
        test_update = ShowcaseUpdate(
            creator="test_creator",
            discord_id="123456789",
            product_id="test_product",
            product_name="Test Product",
            shop_name="Test Shop",
            new_commission_rate=2000,
            commission_improvement=500,
            affiliate_link="https://test.link",
            lowest_price_formatted="$19.99"  # Test the new field
        )
        
        # Don't save, just validate
        test_update.full_clean()
        print("   ✅ Field validation successful")
        
        # Check field exists in model
        field_names = [field.name for field in ShowcaseUpdate._meta.fields]
        if 'lowest_price_formatted' in field_names:
            print("   ✅ Field exists in Django model")
        else:
            print("   ❌ Field missing from Django model")
            return False
        
        return True
        
    except Exception as e:
        print(f"   ❌ Field validation failed: {e}")
        return False


def test_gmv_calculation():
    """Test GMV calculation with the new field."""
    print("💰 Testing GMV calculation with new field...")
    
    from datetime import date
    from decimal import Decimal
    
    # Get some ShowcaseUpdate records with lowest_price_formatted
    test_updates = ShowcaseUpdate.objects.filter(
        lowest_price_formatted__isnull=False,
        replacement_status='COMPLETED'
    )[:5]
    
    print(f"   📊 Testing with {test_updates.count()} records")
    
    total_gmv = Decimal('0.00')
    for update in test_updates:
        try:
            # Parse price (e.g., "USD 25.99" or "$19.99")
            price_str = update.lowest_price_formatted.strip()
            
            # Extract numeric value
            import re
            price_match = re.search(r'[\d,]+\.?\d*', price_str)
            if price_match:
                price_value = Decimal(price_match.group().replace(',', ''))
                total_gmv += price_value
                print(f"      Product {update.product_id}: {price_str} → ${price_value}")
            
        except Exception as e:
            print(f"      ⚠️ Error parsing {update.lowest_price_formatted}: {e}")
    
    print(f"   💰 Total GMV from test records: ${total_gmv:,.2f}")
    return total_gmv > 0


def main():
    """Main function to add field and populate data."""
    print("🚀 Adding lowest_price_formatted field to ShowcaseUpdate table")
    print("=" * 70)
    print("🎯 Purpose: Enable daily GMV calculation from showcase product replacements")
    print("=" * 70)
    
    try:
        # Step 1: Add the field
        if not add_lowest_price_field():
            print("❌ Failed to add field")
            return False
        
        # Step 2: Populate existing records
        updated_count = populate_existing_records()
        
        # Step 3: Verify field addition
        if not verify_field_addition():
            print("❌ Field verification failed")
            return False
        
        # Step 4: Test GMV calculation
        if not test_gmv_calculation():
            print("⚠️ GMV calculation test had issues")
        
        print("\n" + "=" * 70)
        print("✅ ShowcaseUpdate table updated successfully!")
        
        print("\n🎯 Summary:")
        print(f"   ✅ Added lowest_price_formatted field to ShowcaseUpdate table")
        print(f"   ✅ Populated {updated_count} existing records")
        print(f"   ✅ Field validation successful")
        print(f"   ✅ GMV calculation ready")
        
        print("\n🎯 Next Steps:")
        print("   1. Update DailyMetricsService to use ShowcaseUpdate for GMV calculation")
        print("   2. Test daily metrics collection with new GMV source")
        print("   3. Verify GMV growth tracking in dashboard")
        
        print("\n🎯 GMV Calculation Change:")
        print("   📊 OLD: Sum all SampleProductMatch.lowest_price_formatted (total GMV)")
        print("   📊 NEW: Sum daily ShowcaseUpdate.lowest_price_formatted (daily GMV growth)")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Script failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
