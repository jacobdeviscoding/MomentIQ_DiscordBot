from django.core.management.base import BaseCommand
from tiktok.models import TTCreator
from tiktok.services.sample_applications import SampleApplicationService


class Command(BaseCommand):
    help = 'Test commission rate fetching for NEW sample applications'

    def add_arguments(self, parser):
        parser.add_argument(
            '--discord-id',
            type=str,
            help='Discord ID to test commission rates for',
        )

    def handle(self, *args, **options):
        discord_id = options['discord_id']
        
        if not discord_id:
            # Get first creator for testing
            creator = TTCreator.objects.select_related('discord_id').first()
            if not creator:
                self.stdout.write("❌ No creators found")
                return
            discord_id = creator.discord_id.discord_id
            self.stdout.write(f"🎯 Using first creator: {creator.username} (Discord: {discord_id})")
        else:
            self.stdout.write(f"🎯 Testing Discord ID: {discord_id}")
        
        self.stdout.write(
            self.style.SUCCESS('🔍 Testing Commission Rate Fetching')
        )

        try:
            # Test the commission rate fetching method
            service = SampleApplicationService()
            commission_rates = service._get_commission_rates_for_creator(discord_id)
            
            self.stdout.write(f"\n📊 Commission Rates Retrieved:")
            self.stdout.write(f"   Total Products: {len(commission_rates)}")
            
            if commission_rates:
                self.stdout.write(f"\n💰 Commission Rate Details:")
                for i, (product_id, rate) in enumerate(commission_rates.items(), 1):
                    percentage = rate / 100 if rate else 0
                    self.stdout.write(f"   [{i}] Product ID: {product_id}")
                    self.stdout.write(f"       Rate: {rate} ({percentage:.2f}%)")
                    
                    if i >= 10:  # Limit display to first 10
                        remaining = len(commission_rates) - 10
                        if remaining > 0:
                            self.stdout.write(f"   ... and {remaining} more products")
                        break
            else:
                self.stdout.write("   ⚠️ No commission rates found")
                self.stdout.write("   This could mean:")
                self.stdout.write("     - Creator has no showcase products")
                self.stdout.write("     - API call failed")
                self.stdout.write("     - Creator access token issue")
            
            # Test with sample application sync
            self.stdout.write(f"\n🔄 Testing Full Sample Application Sync with Commission Rates...")
            
            # This will trigger the commission rate fetching when NEW applications are found
            result = service.save_sample_applications(
                discord_id=discord_id,
                sample_applications_data=[],  # Empty to test baseline
                sync_run_id=f"test_commission_{discord_id}"
            )
            
            self.stdout.write(f"   Sync Result: {result.get('saved_count', 0)} applications processed")
            
        except Exception as e:
            self.stdout.write(f"❌ Error: {e}")
            import traceback
            self.stdout.write(f"   Traceback: {traceback.format_exc()}")
        
        self.stdout.write(
            self.style.SUCCESS('\n🎉 Commission Rate Testing completed!')
        )
        
        self.stdout.write(f"\n💡 NEXT STEPS:")
        self.stdout.write("   1. Run sample application sync to detect NEW applications")
        self.stdout.write("   2. Check Django Admin -> New Sample Applications")
        self.stdout.write("   3. Look for 'Commission Rate' column showing percentages")
        self.stdout.write("   4. NEW applications should have commission rates populated")
        
        self.stdout.write(f"\n🔧 TESTING WORKFLOW:")
        self.stdout.write("   # 1. Clear existing data")
        self.stdout.write("   python manage.py clear_sample_apps --creator-id {discord_id} --confirm")
        self.stdout.write("")
        self.stdout.write("   # 2. Run first sync (baseline - no NEW apps)")
        self.stdout.write(f"   curl -X POST 'http://localhost:8000/api/v1/tiktok/creator/search-sample-applications/' \\")
        self.stdout.write(f"     -H 'Content-Type: application/json' \\")
        self.stdout.write(f"     -d '{{\"discord_id\": \"{discord_id}\", \"application_statuses\": [\"PENDING\"]}}'")
        self.stdout.write("")
        self.stdout.write("   # 3. Delete some records to simulate NEW applications")
        self.stdout.write("   # 4. Run sync again - should detect NEW apps with commission rates")
