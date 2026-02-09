#!/usr/bin/env python3
"""
Script to fix commission rate calculation bug in existing database records.

This script connects to your database and fixes records where 
calculated_commission_rate > partner_commission_rate due to rounding bug.

Usage:
    python fix_db_commission_rates.py --dry-run    # Preview changes
    python fix_db_commission_rates.py              # Apply fixes
"""

import os
import sys
import math
import argparse

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
import django
django.setup()

from django.db import transaction
from tiktok.tables.campaign_products import CampaignProduct


def calculate_commission_rate_fixed(partner_rate: int, open_collab_rate: int, multiplier: float = 0.50) -> int:
    """
    Calculate commission rate with 50% split and floor rounding.
    Formula: FLOOR(open_collab_rate + (partner_rate - open_collab_rate) * 0.50)
    MomentIQ gets the rounded up portion.
    """
    if not partner_rate or not open_collab_rate:
        return None

    # Convert to percentage values
    open_rate = open_collab_rate / 100
    partner_rate_pct = partner_rate / 100

    # If open collaboration rate is bigger than or equal to partner rate, use partner rate
    if open_rate >= partner_rate_pct:
        return partner_rate

    # Apply the formula: open + (partner - open) * multiplier
    calculated_rate = open_rate + (partner_rate_pct - open_rate) * multiplier

    # Round DOWN (floor) - MomentIQ gets the rounded up portion
    rounded_rate = math.floor(calculated_rate)

    # Ensure calculated rate is within bounds
    rounded_rate = max(open_rate, min(partner_rate_pct, rounded_rate))

    return int(rounded_rate * 100)


def fix_commission_rates(dry_run=True, batch_size=1000):
    """Fix commission rate calculation bug in existing database records."""
    
    print(f"🔧 {'DRY RUN: ' if dry_run else ''}Fixing Commission Rate Bug")
    print("=" * 60)
    
    # Find records with the bug (calculated_commission_rate > partner_commission_rate)
    try:
        buggy_records = CampaignProduct.objects.filter(
            calculated_commission_rate__gt=models.F('partner_commission_rate'),
            calculated_commission_rate__isnull=False,
            partner_commission_rate__isnull=False
        )
        
        total_buggy = buggy_records.count()
        print(f"🐛 Found {total_buggy} records with commission rate bug")
        
        if total_buggy == 0:
            print("✅ No buggy records found - database is clean!")
            return True
        
        # Show some examples
        print("\n📊 Examples of buggy records:")
        for record in buggy_records[:5]:
            print(
                f"   Product {record.product_id}: "
                f"Partner={record.partner_commission_rate/100:.2f}%, "
                f"Calculated={record.calculated_commission_rate/100:.2f}% "
                f"(exceeds by {(record.calculated_commission_rate - record.partner_commission_rate)/100:.2f}%)"
            )
        
        if dry_run:
            print(f"\n🔍 DRY RUN: Would fix {total_buggy} records")
            return True
        
        # Fix the records in batches
        fixed_count = 0
        
        with transaction.atomic():
            # Process all records that need fixing
            all_records = CampaignProduct.objects.filter(
                calculated_commission_rate__isnull=False,
                partner_commission_rate__isnull=False,
                open_collaboration_commission_rate__isnull=False
            )
            
            total_records = all_records.count()
            print(f"🔄 Processing {total_records} total records in batches of {batch_size}")
            
            for i in range(0, total_records, batch_size):
                batch = all_records[i:i + batch_size]
                batch_fixed = 0
                
                for record in batch:
                    # Recalculate with the fixed formula
                    old_calculated = record.calculated_commission_rate
                    new_calculated = calculate_commission_rate_fixed(
                        record.partner_commission_rate,
                        record.open_collaboration_commission_rate
                    )
                    
                    if new_calculated != old_calculated:
                        record.calculated_commission_rate = new_calculated
                        record.save(update_fields=['calculated_commission_rate'])
                        batch_fixed += 1
                        fixed_count += 1
                
                print(f"   Batch {i//batch_size + 1}: Fixed {batch_fixed} records")
        
        print(f"✅ Successfully fixed {fixed_count} commission rate records!")
        
        # Verify the fix
        from django.db import models
        remaining_buggy = CampaignProduct.objects.filter(
            calculated_commission_rate__gt=models.F('partner_commission_rate'),
            calculated_commission_rate__isnull=False,
            partner_commission_rate__isnull=False
        ).count()
        
        if remaining_buggy == 0:
            print("🎉 All commission rate bugs have been fixed!")
            return True
        else:
            print(f"⚠️ {remaining_buggy} records still have the bug - manual review needed")
            return False
            
    except Exception as e:
        print(f"❌ Error fixing commission rates: {e}")
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Fix commission rate calculation bug')
    parser.add_argument('--dry-run', action='store_true', help='Preview changes without applying them')
    parser.add_argument('--batch-size', type=int, default=1000, help='Batch size for processing (default: 1000)')
    
    args = parser.parse_args()
    
    success = fix_commission_rates(dry_run=args.dry_run, batch_size=args.batch_size)
    
    if success:
        print("\n🎉 Commission rate fix completed successfully!")
    else:
        print("\n❌ Commission rate fix encountered errors!")
        sys.exit(1)
