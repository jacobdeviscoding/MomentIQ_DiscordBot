from django.core.management.base import BaseCommand
from tiktok.models import TTCreator
from integration.tiktok import CreatorAPI


class Command(BaseCommand):
    help = 'Test that the token caching fix works'

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🔍 Testing Token Caching Fix')
        )

        # Get first 2 creators for testing
        creators = TTCreator.objects.select_related('discord_id').all()[:2]
        
        if creators.count() < 2:
            self.stdout.write("❌ Need at least 2 creators to test")
            return
        
        creator_api = CreatorAPI()
        
        for i, creator in enumerate(creators, 1):
            discord_id = creator.discord_id.discord_id
            stored_token = creator.access_token[:15] + "..." if creator.access_token else "NO_TOKEN"
            
            self.stdout.write(f"\n[{i}] Testing Creator {creator.id}")
            self.stdout.write(f"   Discord ID: {discord_id}")
            self.stdout.write(f"   Stored Token: {stored_token}")
            
            try:
                # Call API and check what token is actually used
                self.stdout.write(f"   📞 Calling API...")
                
                # This should trigger _set_user_from_discord_id and clear cache
                profile_data = creator_api.get_creator_profile(discord_id=discord_id)
                
                # Check the auth info that was loaded
                if hasattr(creator_api, '_creator_auth_info'):
                    actual_token = creator_api._creator_auth_info.access_token[:15] + "..."
                    self.stdout.write(f"   🔑 Token Used: {actual_token}")
                    
                    if stored_token == actual_token:
                        self.stdout.write(f"   ✅ CORRECT: Using this creator's token!")
                    else:
                        self.stdout.write(f"   ❌ WRONG: Using different token!")
                        self.stdout.write(f"      Expected: {stored_token}")
                        self.stdout.write(f"      Got: {actual_token}")
                else:
                    self.stdout.write(f"   ⚠️  No auth info cached")
                
                if profile_data and profile_data.get('code') == 0:
                    data = profile_data.get('data', {})
                    api_username = data.get('username')
                    self.stdout.write(f"   👤 API Username: {api_username}")
                else:
                    error_msg = profile_data.get('message', 'Unknown error') if profile_data else 'No response'
                    self.stdout.write(f"   ❌ API Error: {error_msg}")
                
            except Exception as e:
                self.stdout.write(f"   ❌ Exception: {e}")
            
            self.stdout.write("   " + "="*50)
        
        self.stdout.write(
            self.style.SUCCESS('\n🎉 Testing completed!')
        )
        
        self.stdout.write(f"\n💡 EXPECTED RESULTS:")
        self.stdout.write("   ✅ Each creator should use their own stored token")
        self.stdout.write("   ✅ 'Token Used' should match 'Stored Token' for each creator")
        self.stdout.write("   ❌ If tokens don't match, caching issue still exists")
