from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from core.logger import logger
from tiktok.services.campaign_products import CampaignProductService


class Command(BaseCommand):
    help = """
    Sync campaign products from TikTok Partner API.
    
    This command fetches products for all campaigns in the database and saves them.
    It's designed to be run on a schedule (e.g., daily) to keep product data up-to-date.
    
    Usage:
        python manage.py sync_campaign_products
        python manage.py sync_campaign_products --verbose
        python manage.py sync_campaign_products --dry-run
    """

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be synced without actually syncing',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output with detailed progress',
        )
        parser.add_argument(
            '--max-campaigns',
            type=int,
            help='Limit the number of campaigns to process (for testing)',
        )
        parser.add_argument(
            '--cleanup-closed-campaigns',
            action='store_true',
            help='Also clean up CLOSED campaigns from campaigns table (removes campaign records)',
        )

    def handle(self, *args, **options):
        start_time = timezone.now()
        
        self.stdout.write(
            self.style.SUCCESS(
                f"🚀 Starting campaign products sync at {start_time.strftime('%Y-%m-%d %H:%M:%S')}"
            )
        )
        
        if options['dry_run']:
            self.stdout.write(
                self.style.WARNING("🔍 DRY RUN MODE - No data will be saved")
            )
        
        if options['verbose']:
            self.stdout.write("📋 Verbose mode enabled")
        
        try:
            # Initialize the service
            service = CampaignProductService()
            
            if options['dry_run']:
                # For dry run, just show what campaigns would be processed
                from tiktok.models import Campaign
                campaign_ids = list(Campaign.objects.values_list('campaign_id', flat=True))
                
                if options['max_campaigns']:
                    campaign_ids = campaign_ids[:options['max_campaigns']]
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f"📊 Would process {len(campaign_ids)} campaigns:"
                    )
                )
                
                for i, campaign_id in enumerate(campaign_ids[:10], 1):  # Show first 10
                    self.stdout.write(f"  {i}. {campaign_id}")
                
                if len(campaign_ids) > 10:
                    self.stdout.write(f"  ... and {len(campaign_ids) - 10} more")
                
                self.stdout.write(
                    self.style.SUCCESS("✅ Dry run completed - no data was modified")
                )
                return
            
            # Perform the actual sync
            if options['verbose']:
                self.stdout.write("🔄 Starting campaign products sync...")
            
            # Modify service to respect max_campaigns limit if provided
            if options['max_campaigns']:
                # This would require modifying the service method to accept a limit
                # For now, we'll just log the limitation
                self.stdout.write(
                    self.style.WARNING(
                        f"⚠️ Max campaigns limit ({options['max_campaigns']}) not yet implemented in service"
                    )
                )
            
            result = service.fetch_and_save_all_campaign_products()

            # Also clean up products from CLOSED campaigns (unless dry run)
            if not options['dry_run']:
                if options['verbose']:
                    self.stdout.write("🧹 Cleaning up products from CLOSED campaigns...")

                cleanup_result = service.cleanup_closed_campaign_products(dry_run=False)

                if options['verbose']:
                    self.stdout.write(
                        f"✅ CLOSED campaign products cleanup: {cleanup_result['products_deleted']} products removed "
                        f"from {cleanup_result['closed_campaigns_found']} CLOSED campaigns"
                    )

                # Also clean up CLOSED campaigns themselves if requested
                if options['cleanup_closed_campaigns']:
                    if options['verbose']:
                        self.stdout.write("🧹 Cleaning up CLOSED campaigns from campaigns table...")

                    campaigns_cleanup_result = service.cleanup_closed_campaigns(dry_run=False)

                    if options['verbose']:
                        self.stdout.write(
                            f"✅ CLOSED campaigns cleanup: {campaigns_cleanup_result['campaigns_deleted']} campaigns removed"
                        )
            else:
                if options['verbose']:
                    self.stdout.write("🔍 DRY RUN: Skipping CLOSED campaign cleanup")
                    if options['cleanup_closed_campaigns']:
                        self.stdout.write("🔍 DRY RUN: Would also clean up CLOSED campaigns from campaigns table")

            # Display results
            end_time = timezone.now()
            duration = end_time - start_time
            
            self.stdout.write("\n" + "="*60)
            self.stdout.write(
                self.style.SUCCESS("🎉 CAMPAIGN PRODUCTS SYNC COMPLETED")
            )
            self.stdout.write("="*60)
            
            # Summary statistics
            self.stdout.write(f"⏱️  Duration: {duration}")
            self.stdout.write(f"📊 Total campaigns: {result['total_campaigns']}")
            self.stdout.write(f"✅ Successful: {result['successful_campaigns']}")
            self.stdout.write(f"❌ Failed: {result['failed_campaigns']}")
            self.stdout.write(f"💾 Products saved: {result['total_products_saved']}")
            self.stdout.write(f"🔄 Products updated: {result['total_products_updated']}")
            
            # Calculate success rate
            if result['total_campaigns'] > 0:
                success_rate = (result['successful_campaigns'] / result['total_campaigns']) * 100
                self.stdout.write(f"📈 Success rate: {success_rate:.1f}%")
            
            # Show errors if any
            if result['errors']:
                self.stdout.write(
                    self.style.ERROR(f"\n⚠️  {len(result['errors'])} errors occurred:")
                )
                for error in result['errors'][:5]:  # Show first 5 errors
                    self.stdout.write(f"   • {error}")
                if len(result['errors']) > 5:
                    self.stdout.write(f"   ... and {len(result['errors']) - 5} more errors")
            
            # Final status
            if result['failed_campaigns'] == 0:
                self.stdout.write(
                    self.style.SUCCESS("\n🎯 All campaigns processed successfully!")
                )
            elif result['successful_campaigns'] > 0:
                self.stdout.write(
                    self.style.WARNING(
                        f"\n⚠️  Partial success: {result['successful_campaigns']}/{result['total_campaigns']} campaigns processed"
                    )
                )
            else:
                self.stdout.write(
                    self.style.ERROR("\n❌ Sync failed - no campaigns were processed successfully")
                )
                raise CommandError("Campaign products sync failed completely")
            
            # Recommendations
            self.stdout.write("\n📋 Next Steps:")
            self.stdout.write("   • Check Django admin: /admin/ → TikTok → Campaign products")
            self.stdout.write("   • Review logs for any issues")
            if result['errors']:
                self.stdout.write("   • Investigate and resolve the errors shown above")
            self.stdout.write("   • Schedule this command to run daily for fresh data")
            
        except Exception as e:
            logger.error(f"❌ Campaign products sync command failed: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            
            self.stdout.write(
                self.style.ERROR(f"❌ Sync failed with error: {str(e)}")
            )
            raise CommandError(f"Campaign products sync failed: {str(e)}")
        
        finally:
            end_time = timezone.now()
            duration = end_time - start_time
            self.stdout.write(
                self.style.SUCCESS(
                    f"\n🏁 Command completed at {end_time.strftime('%Y-%m-%d %H:%M:%S')} (took {duration})"
                )
            )
