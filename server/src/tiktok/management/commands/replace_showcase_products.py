from django.core.management.base import BaseCommand
from tiktok.services.affiliate_links import AffiliateLinkService
from core.logger import logger


class Command(BaseCommand):
    help = 'Replace showcase products with higher commission versions after generating affiliate links'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            help='Limit the number of products to process',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be replaced without actually doing it',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose logging',
        )

    def handle(self, *args, **options):
        """Replace showcase products with better commission versions"""
        
        if options['verbose']:
            logger.info("🔄 Starting showcase product replacement command")
        
        if options['dry_run']:
            self.stdout.write(
                self.style.WARNING('🧪 DRY RUN MODE - No actual changes will be made')
            )
        
        try:
            service = AffiliateLinkService()
            
            if options['dry_run']:
                # For dry run, just show what would be processed
                from tiktok.models import AffiliateLink
                from django.db import models
                
                affiliate_links = AffiliateLink.objects.filter(
                    sample_product_match__isnull=False,
                    sample_product_match__sample_commission_rate__isnull=False,
                    used_commission_rate__gt=models.F('sample_product_match__sample_commission_rate'),
                    used_in_showcase=False  # Only show products not yet replaced
                ).select_related('sample_product_match')
                
                if options['limit']:
                    affiliate_links = affiliate_links[:options['limit']]
                
                self.stdout.write(f"📊 Found {affiliate_links.count()} products that would be replaced:")
                
                for link in affiliate_links:
                    match = link.sample_product_match
                    old_commission = match.sample_commission_rate / 100
                    new_commission = link.used_commission_rate / 100
                    improvement = new_commission - old_commission
                    
                    self.stdout.write(
                        f"  🔄 {match.creator} | {match.product_id} | {match.product_name} | "
                        f"{old_commission:.2f}% → {new_commission:.2f}% (+{improvement:.2f}%)"
                    )
                
                return
            
            # Run the actual replacement process
            result = service.replace_showcase_products_with_better_commissions(
                limit=options['limit']
            )
            
            # Display results
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ Showcase replacement completed successfully!"
                )
            )
            
            self.stdout.write(f"📊 Total processed: {result['total_processed']}")
            self.stdout.write(f"🔄 Products replaced: {result['products_replaced']}")
            self.stdout.write(f"❌ Errors: {len(result['errors'])}")
            self.stdout.write(f"⏱️ Processing time: {result['processing_time']}")
            
            if result['errors']:
                self.stdout.write(
                    self.style.WARNING("⚠️ Errors encountered:")
                )
                for error in result['errors']:
                    self.stdout.write(f"  - {error}")
            
            if result['products_replaced'] > 0:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"🎉 Successfully replaced {result['products_replaced']} showcase products with higher commission rates!"
                    )
                )
            
        except Exception as e:
            logger.error(f"❌ Command failed: {str(e)}")
            self.stdout.write(
                self.style.ERROR(f"❌ Command failed: {str(e)}")
            )
            raise
