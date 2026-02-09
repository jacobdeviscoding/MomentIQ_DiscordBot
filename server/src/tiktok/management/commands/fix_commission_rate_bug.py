"""
Django management command to fix the commission rate calculation bug in existing database records.

This command fixes the critical bug where calculated commission rates could exceed 
partner commission rates due to rounding.

Usage:
    python manage.py fix_commission_rate_bug --dry-run  # Preview changes
    python manage.py fix_commission_rate_bug            # Apply fixes
"""

import math
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db import models
from tiktok.tables.campaign_products import CampaignProduct


class Command(BaseCommand):
    help = 'Fix commission rate calculation bug in existing database records'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be changed without actually making changes',
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=1000,
            help='Number of records to process in each batch (default: 1000)',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        batch_size = options['batch_size']
        
        self.stdout.write(
            self.style.SUCCESS(f"🔧 {'DRY RUN: ' if dry_run else ''}Fixing Commission Rate Bug")
        )
        
        # Find records with the bug (calculated_commission_rate > partner_commission_rate)
        buggy_records = CampaignProduct.objects.filter(
            calculated_commission_rate__gt=models.F('partner_commission_rate'),
            calculated_commission_rate__isnull=False,
            partner_commission_rate__isnull=False
        )
        
        total_buggy = buggy_records.count()
        self.stdout.write(f"🐛 Found {total_buggy} records with commission rate bug")
        
        if total_buggy == 0:
            self.stdout.write(self.style.SUCCESS("✅ No buggy records found - database is clean!"))
            return
        
        # Show some examples
        self.stdout.write("\n📊 Examples of buggy records:")
        for record in buggy_records[:5]:
            self.stdout.write(
                f"   Product {record.product_id}: "
                f"Partner={record.partner_commission_rate/100:.2f}%, "
                f"Calculated={record.calculated_commission_rate/100:.2f}% "
                f"(exceeds by {(record.calculated_commission_rate - record.partner_commission_rate)/100:.2f}%)"
            )
        
        if dry_run:
            self.stdout.write(f"\n🔍 DRY RUN: Would fix {total_buggy} records")
            return
        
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
            self.stdout.write(f"🔄 Processing {total_records} total records in batches of {batch_size}")
            
            for i in range(0, total_records, batch_size):
                batch = all_records[i:i + batch_size]
                batch_fixed = 0
                
                for record in batch:
                    # Recalculate with the fixed formula
                    old_calculated = record.calculated_commission_rate
                    new_calculated = self._calculate_commission_rate_fixed(
                        record.partner_commission_rate,
                        record.open_collaboration_commission_rate
                    )
                    
                    if new_calculated != old_calculated:
                        record.calculated_commission_rate = new_calculated
                        record.save(update_fields=['calculated_commission_rate'])
                        batch_fixed += 1
                        fixed_count += 1
                
                self.stdout.write(f"   Batch {i//batch_size + 1}: Fixed {batch_fixed} records")
        
        self.stdout.write(
            self.style.SUCCESS(f"✅ Successfully fixed {fixed_count} commission rate records!")
        )
        
        # Verify the fix
        remaining_buggy = CampaignProduct.objects.filter(
            calculated_commission_rate__gt=models.F('partner_commission_rate'),
            calculated_commission_rate__isnull=False,
            partner_commission_rate__isnull=False
        ).count()
        
        if remaining_buggy == 0:
            self.stdout.write(self.style.SUCCESS("🎉 All commission rate bugs have been fixed!"))
        else:
            self.stdout.write(
                self.style.WARNING(f"⚠️ {remaining_buggy} records still have the bug - manual review needed")
            )

    def _calculate_commission_rate_fixed(self, partner_rate: int, open_collab_rate: int, multiplier: float = 0.50) -> int:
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
