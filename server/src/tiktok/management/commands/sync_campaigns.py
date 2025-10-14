from django.core.management.base import BaseCommand
from django.utils import timezone
from core.logger import logger
from worker.sync_sample_applications import sync_campaigns_and_products


class Command(BaseCommand):
    help = 'Sync campaigns and campaign products from TikTok API (removes old data and fetches fresh data)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be done without actually making changes',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output',
        )

    def handle(self, *args, **options):
        """Execute the campaign sync command."""
        
        if options['verbose']:
            self.stdout.write("🚀 Starting campaign and campaign products sync...")
            
        start_time = timezone.now()
        
        if options['dry_run']:
            self.stdout.write(
                self.style.WARNING("🧪 DRY RUN MODE - No changes will be made")
            )
            self.stdout.write("\n📋 This command would:")
            self.stdout.write("   1. 🗑️ Delete all existing campaigns and campaign products")
            self.stdout.write("   2. 📥 Fetch fresh campaigns from TikTok Partner API")
            self.stdout.write("   3. 💾 Save campaigns to database")
            self.stdout.write("   4. 📥 Fetch campaign products for all campaigns")
            self.stdout.write("   5. 💾 Save campaign products to database")
            self.stdout.write("   6. 📊 Return comprehensive statistics")
            self.stdout.write("\n⚠️ Use without --dry-run to execute actual sync")
            return
        
        try:
            # Execute the sync task
            if options['verbose']:
                self.stdout.write("🔄 Executing sync_campaigns_and_products task...")
            
            result = sync_campaigns_and_products()
            
            # Display results
            end_time = timezone.now()
            duration = end_time - start_time
            
            self.stdout.write("\n" + "="*60)
            
            if result.get('status') == 'completed':
                self.stdout.write(
                    self.style.SUCCESS("🎉 CAMPAIGN SYNC COMPLETED SUCCESSFULLY")
                )
            elif result.get('status') == 'error':
                self.stdout.write(
                    self.style.ERROR("❌ CAMPAIGN SYNC FAILED")
                )
            else:
                self.stdout.write(
                    self.style.WARNING("⚠️ CAMPAIGN SYNC COMPLETED WITH WARNINGS")
                )
            
            self.stdout.write("="*60)
            
            # Display detailed results
            self.stdout.write(f"\n⏱️ Duration: {duration.total_seconds():.2f} seconds")
            self.stdout.write(f"📊 Status: {result.get('status', 'unknown')}")
            
            # Deletion stats
            self.stdout.write(f"\n🗑️ Deletion Results:")
            self.stdout.write(f"   Campaigns deleted: {result.get('campaigns_deleted', 0)}")
            self.stdout.write(f"   Campaign products deleted: {result.get('campaign_products_deleted', 0)}")
            
            # Fetch and save stats
            self.stdout.write(f"\n📥 Fetch Results:")
            self.stdout.write(f"   Campaigns fetched: {result.get('campaigns_fetched', 0)}")
            self.stdout.write(f"   Campaigns saved: {result.get('campaigns_saved', 0)}")
            self.stdout.write(f"   Campaigns updated: {result.get('campaigns_updated', 0)}")
            self.stdout.write(f"   Campaigns skipped: {result.get('campaigns_skipped', 0)}")
            
            self.stdout.write(f"\n💾 Campaign Products Results:")
            self.stdout.write(f"   Products saved: {result.get('campaign_products_saved', 0)}")
            self.stdout.write(f"   Products updated: {result.get('campaign_products_updated', 0)}")
            self.stdout.write(f"   Successful campaigns: {result.get('successful_campaigns', 0)}")
            self.stdout.write(f"   Failed campaigns: {result.get('failed_campaigns', 0)}")
            
            # Error handling
            errors = result.get('errors', [])
            if errors:
                self.stdout.write(f"\n⚠️ Errors ({len(errors)}):")
                for i, error in enumerate(errors, 1):
                    self.stdout.write(f"   {i}. {error}")
            else:
                self.stdout.write(f"\n✅ No errors reported")
            
            # Success/failure summary
            if result.get('status') == 'completed':
                self.stdout.write(
                    self.style.SUCCESS(
                        f"\n🎉 Successfully synced {result.get('campaigns_saved', 0)} campaigns "
                        f"and {result.get('campaign_products_saved', 0)} products!"
                    )
                )
            elif result.get('status') == 'error':
                error_msg = result.get('error', 'Unknown error occurred')
                self.stdout.write(
                    self.style.ERROR(f"\n❌ Sync failed: {error_msg}")
                )
                return  # Exit with error code
            
            # Next steps
            self.stdout.write(f"\n📋 Next Steps:")
            self.stdout.write(f"   1. Check Django admin: /admin/ → TikTok → Campaigns")
            self.stdout.write(f"   2. Check Django admin: /admin/ → TikTok → Campaign products")
            self.stdout.write(f"   3. Run sample applications sync: python manage.py sync_sample_applications")
            self.stdout.write(f"   4. Run sample product matching: python manage.py match_sample_products")
            
        except Exception as e:
            end_time = timezone.now()
            duration = end_time - start_time
            
            self.stdout.write(
                self.style.ERROR(f"\n❌ Command failed after {duration.total_seconds():.2f}s: {str(e)}")
            )
            
            if options['verbose']:
                import traceback
                self.stdout.write(f"\n🔍 Full traceback:")
                self.stdout.write(traceback.format_exc())
            
            raise  # Re-raise to ensure proper exit code
