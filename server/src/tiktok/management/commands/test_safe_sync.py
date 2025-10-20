from django.core.management.base import BaseCommand
from django.utils import timezone
from core.logger import logger
from worker.sync_sample_applications import sync_campaigns_and_products


class Command(BaseCommand):
    help = 'Test the improved sync_campaigns_and_products function with backup and restore safety'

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
        parser.add_argument(
            '--simulate-api-failure',
            action='store_true',
            help='Simulate API failure to test backup restore functionality',
        )

    def handle(self, *args, **options):
        """Execute the safe sync test command."""
        
        if options['verbose']:
            self.stdout.write("🧪 Testing improved sync_campaigns_and_products with backup safety...")
            
        start_time = timezone.now()
        
        if options['dry_run']:
            self.stdout.write(
                self.style.WARNING("🧪 DRY RUN MODE - No changes will be made")
            )
            self.stdout.write("\n📋 This command would test:")
            self.stdout.write("   1. 💾 Create backup of existing campaigns and products")
            self.stdout.write("   2. 🔍 Test TikTok API connectivity before deleting data")
            self.stdout.write("   3. 🗑️ Delete existing data only if API is working")
            self.stdout.write("   4. 📥 Fetch fresh campaigns from TikTok Partner API")
            self.stdout.write("   5. 💾 Save campaigns and products to database")
            self.stdout.write("   6. 🛡️ Restore backup if API fails after deletion")
            self.stdout.write("\n⚠️ Use without --dry-run to execute actual test")
            return
        
        try:
            # Show current state
            from tiktok.models import Campaign, CampaignProduct
            initial_campaigns = Campaign.objects.count()
            initial_products = CampaignProduct.objects.count()
            
            self.stdout.write(f"\n📊 Initial state:")
            self.stdout.write(f"   Campaigns: {initial_campaigns}")
            self.stdout.write(f"   Campaign Products: {initial_products}")
            
            if options['simulate_api_failure']:
                self.stdout.write(
                    self.style.WARNING("\n⚠️ API failure simulation is not implemented in this test")
                )
                self.stdout.write("   To test API failure handling:")
                self.stdout.write("   1. Temporarily disable internet connection")
                self.stdout.write("   2. Or modify TikTok API credentials to be invalid")
                self.stdout.write("   3. Run the sync and observe backup restore behavior")
            
            # Execute the improved sync task
            if options['verbose']:
                self.stdout.write("\n🔄 Executing improved sync_campaigns_and_products task...")
            
            result = sync_campaigns_and_products()
            
            # Display results
            end_time = timezone.now()
            duration = end_time - start_time
            
            self.stdout.write("\n" + "="*70)
            
            if result.get('status') == 'completed':
                self.stdout.write(
                    self.style.SUCCESS("🎉 SAFE SYNC COMPLETED SUCCESSFULLY")
                )
            elif result.get('status') == 'error_with_backup_restored':
                self.stdout.write(
                    self.style.WARNING("⚠️ API FAILED BUT BACKUP WAS RESTORED")
                )
            elif result.get('status') == 'error_backup_restore_failed':
                self.stdout.write(
                    self.style.ERROR("❌ API FAILED AND BACKUP RESTORE FAILED")
                )
            elif result.get('status') == 'error':
                self.stdout.write(
                    self.style.ERROR("❌ SYNC FAILED")
                )
            else:
                self.stdout.write(
                    self.style.WARNING("⚠️ SYNC COMPLETED WITH WARNINGS")
                )
            
            self.stdout.write(f"\n⏱️ Duration: {duration.total_seconds():.2f} seconds")
            
            # Show detailed results
            self.stdout.write(f"\n📊 Results:")
            self.stdout.write(f"   Status: {result.get('status', 'unknown')}")
            self.stdout.write(f"   Campaigns deleted: {result.get('campaigns_deleted', 0)}")
            self.stdout.write(f"   Campaign products deleted: {result.get('campaign_products_deleted', 0)}")
            self.stdout.write(f"   Campaigns fetched: {result.get('campaigns_fetched', 0)}")
            self.stdout.write(f"   Campaigns saved: {result.get('campaigns_saved', 0)}")
            self.stdout.write(f"   Campaign products saved: {result.get('campaign_products_saved', 0)}")
            self.stdout.write(f"   Backup used: {result.get('backup_used', False)}")
            
            if result.get('backup_used'):
                self.stdout.write(f"   Campaigns restored: {result.get('campaigns_restored', 0)}")
                self.stdout.write(f"   Products restored: {result.get('products_restored', 0)}")
            
            # Show current state after sync
            final_campaigns = Campaign.objects.count()
            final_products = CampaignProduct.objects.count()
            
            self.stdout.write(f"\n📊 Final state:")
            self.stdout.write(f"   Campaigns: {final_campaigns}")
            self.stdout.write(f"   Campaign Products: {final_products}")
            
            # Show errors if any
            if result.get('errors'):
                self.stdout.write(
                    self.style.ERROR(f"\n⚠️  {len(result['errors'])} errors occurred:")
                )
                for error in result['errors'][:5]:  # Show first 5 errors
                    self.stdout.write(f"   • {error}")
                if len(result['errors']) > 5:
                    self.stdout.write(f"   ... and {len(result['errors']) - 5} more errors")
            
            # Success/failure summary
            if result.get('status') == 'completed':
                self.stdout.write(
                    self.style.SUCCESS(
                        f"\n🎉 Successfully synced {result.get('campaigns_saved', 0)} campaigns "
                        f"and {result.get('campaign_products_saved', 0)} products!"
                    )
                )
            elif result.get('status') == 'error_with_backup_restored':
                self.stdout.write(
                    self.style.WARNING(
                        f"\n⚠️ API failed but data was safely restored from backup. "
                        f"No data loss occurred."
                    )
                )
            elif result.get('status') in ['error', 'error_backup_restore_failed']:
                error_msg = result.get('error', 'Unknown error occurred')
                self.stdout.write(
                    self.style.ERROR(f"\n❌ Sync failed: {error_msg}")
                )
                if result.get('status') == 'error_backup_restore_failed':
                    self.stdout.write(
                        self.style.ERROR("❌ Critical: Backup restore also failed - data may be lost!")
                    )
                return  # Exit with error code
            
            # Recommendations
            self.stdout.write("\n📋 Next Steps:")
            self.stdout.write("   • Check Django admin: /admin/ → TikTok → Campaigns & Campaign products")
            self.stdout.write("   • Review logs for any backup/restore operations")
            if result.get('errors'):
                self.stdout.write("   • Investigate and resolve the errors shown above")
            if result.get('backup_used'):
                self.stdout.write("   • Check TikTok API connectivity and credentials")
                self.stdout.write("   • Retry sync when API is working properly")
            self.stdout.write("   • Monitor daily cron job for consistent behavior")
            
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
