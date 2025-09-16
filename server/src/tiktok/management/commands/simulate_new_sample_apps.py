from django.core.management.base import BaseCommand
from tiktok.models import TTCreator, SampleApplication
from tiktok.services.sample_applications import SampleApplicationService
from integration.tiktok import CreatorAPI


class Command(BaseCommand):
    help = 'Simulate NEW sample applications to test commission rate functionality'

    def add_arguments(self, parser):
        parser.add_argument(
            '--discord-id',
            type=str,
            required=True,
            help='Discord ID to simulate NEW applications for',
        )
        parser.add_argument(
            '--delete-count',
            type=int,
            default=2,
            help='Number of existing applications to delete (default: 2)',
        )

    def handle(self, *args, **options):
        discord_id = options['discord_id']
        delete_count = options['delete_count']
        
        self.stdout.write(
            self.style.SUCCESS('🎭 Simulating NEW Sample Applications')
        )
        
        try:
            # Get creator
            creator = TTCreator.objects.select_related('discord_id').get(
                discord_id__discord_id=discord_id
            )
            self.stdout.write(f"👤 Creator: {creator.username} (Discord: {discord_id})")
            
            # Check existing sample applications
            existing_apps = SampleApplication.objects.filter(creator=creator)
            total_existing = existing_apps.count()
            
            self.stdout.write(f"📊 Current Sample Applications: {total_existing}")
            
            if total_existing == 0:
                self.stdout.write("❌ No existing sample applications found.")
                self.stdout.write("   Run a sample application sync first to create baseline data.")
                return
            
            if delete_count > total_existing:
                delete_count = total_existing
                self.stdout.write(f"⚠️ Reducing delete count to {delete_count} (all existing apps)")
            
            # Step 1: Delete some existing applications to simulate "new" ones
            apps_to_delete = existing_apps[:delete_count]
            deleted_ids = []
            
            self.stdout.write(f"\n🗑️ Deleting {delete_count} existing applications:")
            for app in apps_to_delete:
                deleted_ids.append(app.sample_application_id)
                self.stdout.write(f"   - {app.sample_application_id} ({app.product_title[:50]}...)")
                app.delete()
            
            self.stdout.write(f"✅ Deleted {len(deleted_ids)} applications")
            
            # Step 2: Fetch current data from API
            self.stdout.write(f"\n📞 Fetching current sample applications from TikTok API...")
            
            creator_api = CreatorAPI()
            api_data = creator_api.search_sample_applications(
                discord_id=discord_id,
                application_statuses=["PENDING", "AWAITING_SHIPMENT"]
            )
            
            if not api_data or api_data.get('code') != 0:
                error_msg = api_data.get('message', 'Unknown error') if api_data else 'No response'
                self.stdout.write(f"❌ API Error: {error_msg}")
                return
            
            sample_applications = api_data.get('sample_applications', [])
            self.stdout.write(f"📦 API returned {len(sample_applications)} sample applications")
            
            # Step 3: Run sync - should detect deleted apps as "NEW"
            self.stdout.write(f"\n🔄 Running sample application sync...")
            
            service = SampleApplicationService()
            result = service.save_sample_applications(
                discord_id=discord_id,
                sample_applications_data=sample_applications,
                sync_run_id=f"simulate_new_{discord_id}"
            )
            
            # Display results
            saved_count = result.get('saved_count', 0)
            new_count = result.get('new_count', 0)
            
            self.stdout.write(f"\n📊 Sync Results:")
            self.stdout.write(f"   Total Processed: {saved_count}")
            self.stdout.write(f"   NEW Applications: {new_count}")
            
            if new_count > 0:
                self.stdout.write(f"   ✅ SUCCESS: {new_count} NEW applications detected!")
                self.stdout.write(f"   💰 Commission rates should be populated for these NEW apps")
            else:
                self.stdout.write(f"   ⚠️ No NEW applications detected")
                self.stdout.write(f"   This might mean the deleted apps weren't in the current API response")
            
            # Step 4: Check NewSampleApplication records
            from tiktok.models import NewSampleApplication
            
            new_apps = NewSampleApplication.objects.filter(
                creator=creator,
                sync_run_id=f"simulate_new_{discord_id}"
            ).order_by('-detected_at')
            
            self.stdout.write(f"\n🆕 NEW Sample Application Records:")
            self.stdout.write(f"   Total NEW records: {new_apps.count()}")
            
            for i, new_app in enumerate(new_apps[:5], 1):  # Show first 5
                commission_display = "N/A"
                if new_app.commission_rate is not None:
                    percentage = new_app.commission_rate / 100
                    commission_display = f"{percentage:.2f}%"
                
                self.stdout.write(f"   [{i}] {new_app.sample_application_id}")
                self.stdout.write(f"       Product: {new_app.product_title[:50]}...")
                self.stdout.write(f"       Commission: {commission_display}")
                self.stdout.write(f"       Status: {new_app.status}")
            
            if new_apps.count() > 5:
                self.stdout.write(f"   ... and {new_apps.count() - 5} more")
            
        except TTCreator.DoesNotExist:
            self.stdout.write(f"❌ Creator with Discord ID {discord_id} not found")
            return
        except Exception as e:
            self.stdout.write(f"❌ Error: {e}")
            import traceback
            self.stdout.write(f"   Traceback: {traceback.format_exc()}")
            return
        
        self.stdout.write(
            self.style.SUCCESS('\n🎉 Simulation completed!')
        )
        
        self.stdout.write(f"\n🔍 CHECK RESULTS:")
        self.stdout.write("   1. Django Admin -> New Sample Applications")
        self.stdout.write("   2. Look for records with today's date")
        self.stdout.write("   3. Check 'Commission Rate' column")
        self.stdout.write("   4. Filter by sync_run_id: simulate_new_{discord_id}")
        
        self.stdout.write(f"\n💡 WHAT HAPPENED:")
        self.stdout.write(f"   1. Deleted {delete_count} existing sample applications")
        self.stdout.write("   2. Fetched current data from TikTok API")
        self.stdout.write("   3. Sync detected deleted apps as 'NEW' applications")
        self.stdout.write("   4. Commission rates fetched from showcase products API")
        self.stdout.write("   5. NEW applications saved with commission rate data")
