from django.core.management.base import BaseCommand
from tiktok.models import SampleApplication, TTCreator
from core.models import User
from integration.tiktok import CreatorAPI
from tiktok.services.sample_applications import SampleApplicationService


class Command(BaseCommand):
    help = 'Debug sample applications comparison logic'

    def add_arguments(self, parser):
        parser.add_argument(
            '--creator-id',
            type=str,
            required=True,
            help='Discord ID of creator to debug',
        )

    def handle(self, *args, **options):
        discord_id = options['creator_id']
        
        self.stdout.write(
            self.style.SUCCESS(f'🔍 Debugging sample applications for creator: {discord_id}')
        )

        try:
            # Step 1: Check if creator exists
            user = User.objects.get(discord_id=discord_id)
            creator = TTCreator.objects.get(discord_id=user)
            self.stdout.write(f"✅ Creator found: {creator.username}")

            # Step 2: Check existing sample applications in database
            existing_apps = SampleApplication.objects.filter(creator=creator)
            existing_app_ids = set(existing_apps.values_list('sample_application_id', flat=True))
            
            self.stdout.write(f"📊 Existing sample applications in database: {len(existing_app_ids)}")
            if existing_app_ids:
                self.stdout.write(f"🆔 Existing IDs (first 5): {list(existing_app_ids)[:5]}")

            # Step 3: Get sample applications from API
            creator_api = CreatorAPI()
            api_data = creator_api.search_sample_applications(
                discord_id=discord_id,
                application_statuses=["PENDING", "AWAITING_SHIPMENT"]
            )
            
            api_apps = api_data.get('sample_applications', [])
            api_app_ids = set(app.get('id') for app in api_apps if app.get('id'))
            
            self.stdout.write(f"📡 Sample applications from API: {len(api_app_ids)}")
            if api_app_ids:
                self.stdout.write(f"🆔 API IDs (first 5): {list(api_app_ids)[:5]}")

            # Step 4: Compare and find differences
            new_in_api = api_app_ids - existing_app_ids
            removed_from_api = existing_app_ids - api_app_ids
            common_ids = api_app_ids & existing_app_ids

            self.stdout.write(f"\n🔍 COMPARISON RESULTS:")
            self.stdout.write(f"  📈 NEW in API (not in DB): {len(new_in_api)}")
            self.stdout.write(f"  📉 REMOVED from API (in DB but not API): {len(removed_from_api)}")
            self.stdout.write(f"  🔄 COMMON (in both): {len(common_ids)}")

            if new_in_api:
                self.stdout.write(f"\n🆕 NEW Application IDs:")
                for app_id in list(new_in_api)[:10]:  # Show first 10
                    self.stdout.write(f"    - {app_id}")

            if removed_from_api:
                self.stdout.write(f"\n❌ REMOVED Application IDs:")
                for app_id in list(removed_from_api)[:10]:  # Show first 10
                    self.stdout.write(f"    - {app_id}")

            # Step 5: Test the service logic
            self.stdout.write(f"\n🧪 TESTING SERVICE LOGIC:")
            service = SampleApplicationService()
            result = service.save_sample_applications(
                discord_id=discord_id,
                sample_applications_data=api_apps
            )

            self.stdout.write(f"📊 Service Results:")
            self.stdout.write(f"  - Saved count: {result.get('saved_count', 0)}")
            self.stdout.write(f"  - New count: {result.get('new_count', 0)}")
            self.stdout.write(f"  - New app IDs: {result.get('new_application_ids', [])}")
            self.stdout.write(f"  - Total from API: {result.get('total_from_api', 0)}")
            self.stdout.write(f"  - Existing count: {result.get('existing_count', 0)}")

            # Step 6: Check database after save
            updated_existing_apps = SampleApplication.objects.filter(creator=creator)
            updated_existing_app_ids = set(updated_existing_apps.values_list('sample_application_id', flat=True))
            
            self.stdout.write(f"\n📊 After save - Total in database: {len(updated_existing_app_ids)}")

            # Step 7: Detailed analysis
            if len(new_in_api) == 0 and len(api_apps) > 0:
                self.stdout.write(f"\n⚠️  POTENTIAL ISSUE DETECTED:")
                self.stdout.write(f"   - API returned {len(api_apps)} applications")
                self.stdout.write(f"   - But 0 were detected as NEW")
                self.stdout.write(f"   - This suggests all API applications already exist in database")
                
                # Check if IDs match exactly
                sample_api_id = list(api_app_ids)[0] if api_app_ids else None
                sample_db_id = list(existing_app_ids)[0] if existing_app_ids else None
                
                if sample_api_id and sample_db_id:
                    self.stdout.write(f"   - Sample API ID: '{sample_api_id}' (type: {type(sample_api_id)})")
                    self.stdout.write(f"   - Sample DB ID: '{sample_db_id}' (type: {type(sample_db_id)})")
                    self.stdout.write(f"   - Are they equal? {sample_api_id == sample_db_id}")

        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'❌ User with Discord ID {discord_id} not found')
            )
        except TTCreator.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'❌ TTCreator with Discord ID {discord_id} not found')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error: {str(e)}')
            )

        self.stdout.write(
            self.style.SUCCESS('🎉 Debug completed!')
        )
