"""
Management command to migrate the database and backfill calculated commission rates.
This command handles the database migration and populates existing records with calculated rates.
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from tiktok.models import CampaignProduct
import math
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Migrate database and backfill calculated commission rates for existing campaign products'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be updated without actually making changes',
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Number of records to process in each batch (default: 100)',
        )
        parser.add_argument(
            '--multiplier',
            type=float,
            default=0.75,
            help='Commission rate multiplier (default: 0.75)',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS("🔄 Starting Commission Rate Migration and Backfill")
        )

        # Show current statistics
        self._show_current_statistics()

        if options['dry_run']:
            self.stdout.write(
                self.style.WARNING("🧪 DRY RUN MODE - No changes will be made")
            )
            self._simulate_backfill(options['batch_size'], options['multiplier'])
        else:
            self._run_backfill(options['batch_size'], options['multiplier'])

    def _show_current_statistics(self):
        """Show current database statistics."""
        self.stdout.write("\n📊 Current Database Statistics:")
        
        total_products = CampaignProduct.objects.count()
        
        # Count products with commission rate data
        products_with_rates = CampaignProduct.objects.filter(
            partner_commission_rate__isnull=False,
            open_collaboration_commission_rate__isnull=False
        ).count()
        
        # Count products that already have calculated rates (if column exists)
        try:
            products_with_calculated = CampaignProduct.objects.filter(
                calculated_commission_rate__isnull=False
            ).count()
        except Exception:
            products_with_calculated = 0  # Column doesn't exist yet
        
        self.stdout.write(f"  📋 Total campaign products: {total_products}")
        self.stdout.write(f"  📋 Products with commission rate data: {products_with_rates}")
        self.stdout.write(f"  📋 Products with calculated rates: {products_with_calculated}")
        
        if products_with_rates > products_with_calculated:
            need_backfill = products_with_rates - products_with_calculated
            self.stdout.write(
                self.style.WARNING(f"  ⚠️ Products needing backfill: {need_backfill}")
            )

    def _calculate_commission_rate(self, partner_rate: int, open_collab_rate: int, multiplier: float = 0.75) -> int:
        """
        Calculate commission rate using the formula:
        (partner_commission_rate/100 - open_collaboration_commission_rate/100) * multiplier + open_collaboration_commission_rate/100
        """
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

    def _simulate_backfill(self, batch_size, multiplier):
        """Simulate the backfill process without making changes."""
        self.stdout.write("\n🧪 Simulating Commission Rate Backfill...")
        
        # Get products that need backfill
        products_query = CampaignProduct.objects.filter(
            partner_commission_rate__isnull=False,
            open_collaboration_commission_rate__isnull=False
        )
        
        try:
            # Exclude products that already have calculated rates
            products_query = products_query.filter(calculated_commission_rate__isnull=True)
        except Exception:
            # Column doesn't exist yet, so all products need calculation
            pass
        
        products = products_query[:20]  # Show first 20 for simulation
        
        self.stdout.write(f"  📊 Would process {products_query.count()} products in batches of {batch_size}")
        self.stdout.write(f"  📊 Using multiplier: {multiplier}")
        
        if products:
            self.stdout.write("\n  📋 Sample calculations:")
            for i, product in enumerate(products[:10], 1):
                calculated_rate = self._calculate_commission_rate(
                    product.partner_commission_rate,
                    product.open_collaboration_commission_rate,
                    multiplier
                )
                
                if calculated_rate:
                    open_pct = product.open_collaboration_commission_rate / 100
                    partner_pct = product.partner_commission_rate / 100
                    calc_pct = calculated_rate / 100
                    
                    self.stdout.write(
                        f"    [{i}] Product {product.product_id}: "
                        f"{open_pct:.0f}/{partner_pct:.0f} → {calc_pct:.0f}%"
                    )

    def _run_backfill(self, batch_size, multiplier):
        """Run the actual backfill process."""
        self.stdout.write("\n🚀 Running Commission Rate Backfill...")
        
        # Get products that need backfill
        products_query = CampaignProduct.objects.filter(
            partner_commission_rate__isnull=False,
            open_collaboration_commission_rate__isnull=False
        )
        
        try:
            # Exclude products that already have calculated rates
            products_query = products_query.filter(calculated_commission_rate__isnull=True)
        except Exception:
            # Column doesn't exist yet, so all products need calculation
            pass
        
        total_products = products_query.count()
        updated_count = 0
        error_count = 0
        
        self.stdout.write(f"  📊 Processing {total_products} products in batches of {batch_size}")
        
        # Process in batches
        for offset in range(0, total_products, batch_size):
            batch_products = products_query[offset:offset + batch_size]
            
            with transaction.atomic():
                for product in batch_products:
                    try:
                        calculated_rate = self._calculate_commission_rate(
                            product.partner_commission_rate,
                            product.open_collaboration_commission_rate,
                            multiplier
                        )
                        
                        if calculated_rate is not None:
                            product.calculated_commission_rate = calculated_rate
                            product.save(update_fields=['calculated_commission_rate'])
                            updated_count += 1
                            
                    except Exception as e:
                        error_count += 1
                        self.stdout.write(
                            self.style.ERROR(f"    ❌ Error updating product {product.product_id}: {str(e)}")
                        )
            
            # Progress update
            progress = min(offset + batch_size, total_products)
            self.stdout.write(f"  📈 Progress: {progress}/{total_products} products processed")
        
        # Final results
        self.stdout.write("\n✅ Backfill completed!")
        self.stdout.write(f"  📊 Total products processed: {total_products}")
        self.stdout.write(f"  ✅ Successfully updated: {updated_count}")
        self.stdout.write(f"  ❌ Errors encountered: {error_count}")
        
        if updated_count > 0:
            success_rate = (updated_count / total_products) * 100
            self.stdout.write(f"  📈 Success rate: {success_rate:.1f}%")
            
            # Show some examples
            self.stdout.write("\n  📋 Sample results:")
            sample_products = CampaignProduct.objects.filter(
                calculated_commission_rate__isnull=False
            )[:5]
            
            for product in sample_products:
                open_pct = product.open_collaboration_commission_rate / 100 if product.open_collaboration_commission_rate else 0
                partner_pct = product.partner_commission_rate / 100 if product.partner_commission_rate else 0
                calc_pct = product.calculated_commission_rate / 100 if product.calculated_commission_rate else 0
                
                self.stdout.write(
                    f"    📦 {product.name[:30]}... | "
                    f"{open_pct:.0f}/{partner_pct:.0f} → {calc_pct:.0f}%"
                )
