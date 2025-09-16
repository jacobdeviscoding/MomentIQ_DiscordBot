from django.core.management.base import BaseCommand
from tiktok.models import TTCreator
from integration.tiktok import CreatorAPI


class Command(BaseCommand):
    help = 'Test that each Discord ID uses its own access token'

    def add_arguments(self, parser):
        parser.add_argument(
            '--discord-ids',
            type=str,
            help='Comma-separated Discord IDs to test (if not provided, tests all)',
        )

    def handle(self, *args, **options):
        discord_ids_input = options['discord_ids']
        
        if discord_ids_input:
            discord_ids = [id.strip() for id in discord_ids_input.split(',')]
            creators = TTCreator.objects.select_related('discord_id').filter(
                discord_id__discord_id__in=discord_ids
            )
            self.stdout.write(f"🎯 Testing specific Discord IDs: {discord_ids}")
        else:
            creators = TTCreator.objects.select_related('discord_id').all()
            self.stdout.write("🔄 Testing all creators")
        
        total_creators = creators.count()
        self.stdout.write(f"📊 Found {total_creators} creators to test")
        
        if total_creators == 0:
            self.stdout.write("❌ No creators found")
            return
        
        self.stdout.write(
            self.style.SUCCESS('🔍 Testing Individual Access Tokens')
        )

        creator_api = CreatorAPI()
        
        for i, creator in enumerate(creators, 1):
            discord_id = creator.discord_id.discord_id
            stored_username = creator.username
            stored_token = creator.access_token[:10] + "..." if creator.access_token else "NO_TOKEN"
            
            self.stdout.write(f"\n[{i}/{total_creators}] Testing Creator ID {creator.id}")
            self.stdout.write(f"   Discord ID: {discord_id}")
            self.stdout.write(f"   Stored Username: {stored_username}")
            self.stdout.write(f"   Stored Token: {stored_token}")
            
            try:
                # Test creator profile API - should use this creator's token
                self.stdout.write(f"   📞 Calling get_creator_profile...")
                profile_data = creator_api.get_creator_profile(discord_id=discord_id)
                
                if profile_data and profile_data.get('code') == 0:
                    data = profile_data.get('data', {})
                    api_username = data.get('username')
                    creator_user_open_id = data.get('creator_user_open_id')
                    
                    self.stdout.write(f"   ✅ API Username: {api_username}")
                    self.stdout.write(f"   🆔 Creator Open ID: {creator_user_open_id}")
                    
                    # Check if this matches what we expect
                    if stored_username == api_username:
                        self.stdout.write(f"   ✅ Username matches - using correct token!")
                    else:
                        self.stdout.write(f"   ⚠️  Username mismatch:")
                        self.stdout.write(f"      Expected: {stored_username}")
                        self.stdout.write(f"      Got: {api_username}")
                    
                    # Test sample applications count
                    self.stdout.write(f"   📞 Calling search_sample_applications...")
                    sample_apps_data = creator_api.search_sample_applications(
                        discord_id=discord_id,
                        application_statuses=["PENDING", "AWAITING_SHIPMENT"]
                    )
                    
                    sample_count = len(sample_apps_data.get('sample_applications', []))
                    self.stdout.write(f"   📦 Sample Applications: {sample_count}")
                    
                else:
                    error_code = profile_data.get('code', 'unknown') if profile_data else 'no_response'
                    error_message = profile_data.get('message', 'Unknown error') if profile_data else 'No response'
                    self.stdout.write(f"   ❌ API Error: Code {error_code} - {error_message}")
                
            except Exception as e:
                self.stdout.write(f"   ❌ Exception: {e}")
            
            self.stdout.write("   " + "="*50)
        
        self.stdout.write(
            self.style.SUCCESS('\n🎉 Testing completed!')
        )
        
        self.stdout.write(f"\n💡 WHAT TO LOOK FOR:")
        self.stdout.write("   ✅ Each Discord ID should return its own username")
        self.stdout.write("   ✅ Each Discord ID should return different sample application counts")
        self.stdout.write("   ❌ If all return same username/count, tokens are still shared")
        
        self.stdout.write(f"\n🔧 IF ISSUES PERSIST:")
        self.stdout.write("   1. Check that each TTCreator has a different access_token")
        self.stdout.write("   2. Verify TikTok auth process creates separate tokens")
        self.stdout.write("   3. Check TikTok API documentation for multi-user setup")
