from django.core.management.base import BaseCommand
from django.utils import timezone
from worker.sync_sample_applications import sync_all_tiktok_data


class Command(BaseCommand):
    help = 'Comprehensive sync of all TikTok data (campaigns, campaign products, showcase products) with sequence reset'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be done without actually executing',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show detailed output',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        verbose = options['verbose']

        self.stdout.write("=" * 80)
        self.stdout.write(
            self.style.SUCCESS("🚀 COMPREHENSIVE TIKTOK DATA SYNC")
        )
        self.stdout.write("=" * 80)
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING("🔍 DRY RUN MODE - No actual changes will be made")
            )
        
        self.stdout.write("\n📋 This command will:")
        self.stdout.write("   1. 🗑️ Clear ALL TikTok tables (campaigns, campaign products, showcase products)")
        self.stdout.write("   2. 🔄 Reset auto-increment sequences (IDs start from 1)")
        self.stdout.write("   3. 📥 Fetch ONGOING campaigns from TikTok Partner API")
        self.stdout.write("   4. 💾 Save campaigns to database")
        self.stdout.write("   5. 📥 Fetch campaign products for all campaigns")
        self.stdout.write("   6. 💾 Save campaign products to database")
        self.stdout.write("   7. 📦 Fetch showcase products for all creators")
        self.stdout.write("   8. 💾 Save showcase products to database")
        self.stdout.write("   9. 📊 Return comprehensive statistics")
        
        self.stdout.write(f"\n⚠️ WARNING: This will DELETE ALL existing TikTok data!")
        self.stdout.write("   - All campaigns will be removed")
        self.stdout.write("   - All campaign products will be removed")
        self.stdout.write("   - All showcase products will be removed")
        self.stdout.write("   - Database sequences will be reset")
        
        if not dry_run:
            confirm = input("\nAre you sure you want to proceed? (yes/no): ")
            if confirm.lower() != 'yes':
                self.stdout.write(self.style.WARNING("Operation cancelled."))
                return

        self.stdout.write("\n" + "="*60)
        
        if dry_run:
            self.stdout.write(
                self.style.SUCCESS("✅ DRY RUN COMPLETED - No changes made")
            )
            self.stdout.write("\nTo execute for real, run:")
            self.stdout.write("  python manage.py sync_all_tiktok_data")
            return

        # Execute the actual sync
        start_time = timezone.now()
        
        if verbose:
            self.stdout.write("🚀 Starting comprehensive TikTok data sync...")
        
        try:
            result = sync_all_tiktok_data()
            
            end_time = timezone.now()
            duration = end_time - start_time
            
            if result.get('status') == 'completed':
                self.stdout.write("\n" + "="*60)
                self.stdout.write(
                    self.style.SUCCESS("🎉 COMPREHENSIVE SYNC COMPLETED SUCCESSFULLY")
                )
                self.stdout.write("="*60)
                
                summary = result.get('summary', {})
                self.stdout.write(f"\n📊 FINAL RESULTS:")
                self.stdout.write(f"   ⏱️ Duration: {duration}")
                self.stdout.write(f"   🗑️ Total records deleted: {result.get('total_records_deleted', 0)}")
                self.stdout.write(f"   📈 Campaigns saved: {summary.get('campaigns_saved', 0)}")
                self.stdout.write(f"   📦 Campaign products saved: {summary.get('campaign_products_saved', 0)}")
                self.stdout.write(f"   🎯 Showcase products saved: {summary.get('showcase_products_saved', 0)}")
                self.stdout.write(f"   👥 Creators processed: {summary.get('creators_processed', 0)}")
                self.stdout.write(f"   🔄 Sequences reset: {'✅ YES' if summary.get('sequence_reset') else '❌ NO'}")
                
                if verbose and result.get('deletion_stats'):
                    self.stdout.write(f"\n🗑️ DELETION BREAKDOWN:")
                    for table, count in result['deletion_stats'].items():
                        self.stdout.write(f"   - {table}: {count} records")
                
                self.stdout.write(f"\n✅ All TikTok data has been refreshed with clean IDs starting from 1!")
                
            else:
                self.stdout.write(
                    self.style.ERROR(f"❌ SYNC FAILED: {result.get('error', 'Unknown error')}")
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ SYNC FAILED: {str(e)}")
            )
            if verbose:
                import traceback
                self.stdout.write(f"🔍 Full traceback:\n{traceback.format_exc()}")
        
        self.stdout.write("\n" + "="*60)
        self.stdout.write("📋 Available individual sync commands:")
        self.stdout.write("   - python manage.py sync_campaigns")
        self.stdout.write("   - python manage.py sync_campaign_products")
        self.stdout.write("   - python manage.py sync_showcase_products")
        self.stdout.write("\n🔧 Celery task name: sync_all_tiktok_data")
        self.stdout.write("🕐 Scheduled to run daily in production")
