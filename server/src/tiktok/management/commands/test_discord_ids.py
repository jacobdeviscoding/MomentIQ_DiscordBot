from django.core.management.base import BaseCommand
from tiktok.models import TTCreator
from integration.tiktok import CreatorAPI


class Command(BaseCommand):
    help = 'Test specific Discord IDs to see what TikTok API returns'

    def add_arguments(self, parser):
        parser.add_argument(
            '--discord-ids',
            type=str,
            required=True,
            help='Comma-separated Discord IDs to test (e.g., "123,456,789")',
        )

    def handle(self, *args, **options):
        discord_ids_input = options['discord_ids']
        discord_ids = [id.strip() for id in discord_ids_input.split(',')]
        
        self.stdout.write(
            self.style.SUCCESS(f'🔍 Testing {len(discord_ids)} Discord IDs')
        )

        creator_api = CreatorAPI()
        
        for i, discord_id in enumerate(discord_ids, 1):
            self.stdout.write(f"\n[{i}/{len(discord_ids)}] Testing Discord ID: {discord_id}")
            
            # Check if this Discord ID exists in our database
            try:
                creator = TTCreator.objects.select_related('discord_id').get(
                    discord_id__discord_id=discord_id
                )
                self.stdout.write(f"   📊 Database: Creator ID {creator.id}, Username: '{creator.username}'")
            except TTCreator.DoesNotExist:
                self.stdout.write(f"   ❌ Not found in database")
                continue
            
            try:
                # Test creator profile API
                self.stdout.write(f"   📞 Calling get_creator_profile...")
                profile_data = creator_api.get_creator_profile(discord_id=discord_id)
                
                if profile_data and profile_data.get('code') == 0:
                    data = profile_data.get('data', {})
                    api_username = data.get('username')
                    creator_user_open_id = data.get('creator_user_open_id')
                    
                    self.stdout.write(f"   ✅ TikTok Username: {api_username}")
                    self.stdout.write(f"   🆔 Creator Open ID: {creator_user_open_id}")
                    
                    # Test sample applications API
                    self.stdout.write(f"   📞 Calling search_sample_applications...")
                    sample_apps_data = creator_api.search_sample_applications(
                        discord_id=discord_id,
                        application_statuses=["PENDING", "AWAITING_SHIPMENT"]
                    )
                    
                    sample_applications = sample_apps_data.get('sample_applications', [])
                    sample_count = len(sample_applications)
                    
                    self.stdout.write(f"   📦 Sample Applications: {sample_count}")
                    
                    # Show first few sample application IDs for comparison
                    if sample_applications:
                        first_few_ids = [app.get('id') for app in sample_applications[:3]]
                        self.stdout.write(f"   🆔 First 3 Sample App IDs: {first_few_ids}")
                    
                    # Check if username in database matches API
                    if creator.username != api_username:
                        self.stdout.write(f"   ⚠️  USERNAME MISMATCH:")
                        self.stdout.write(f"      Database: '{creator.username}'")
                        self.stdout.write(f"      TikTok API: '{api_username}'")
                    else:
                        self.stdout.write(f"   ✅ Username matches between database and API")
                
                else:
                    error_code = profile_data.get('code', 'unknown') if profile_data else 'no_response'
                    error_message = profile_data.get('message', 'Unknown error') if profile_data else 'No response'
                    self.stdout.write(f"   ❌ Profile API Error: Code {error_code} - {error_message}")
                
            except Exception as e:
                self.stdout.write(f"   ❌ Exception: {e}")
            
            self.stdout.write("   " + "="*50)
        
        self.stdout.write(
            self.style.SUCCESS('\n🎉 Testing completed!')
        )
        
        self.stdout.write(f"\n💡 NEXT STEPS:")
        self.stdout.write("   1. If usernames don't match, run: python manage.py update_creator_usernames")
        self.stdout.write("   2. If sample counts are different, these are different TikTok creators")
        self.stdout.write("   3. If sample counts are the same, these might be duplicate accounts")
