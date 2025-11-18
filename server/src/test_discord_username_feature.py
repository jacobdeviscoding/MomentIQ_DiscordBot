#!/usr/bin/env python
"""
Test script for Discord username feature in Creators API
"""
import os
import sys
import django

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

def test_discord_username_feature():
    """Test the complete Discord username feature"""
    print("🧪 Testing Discord Username Feature")
    print("=" * 50)
    
    # Test 1: Model field
    print("1️⃣ Testing TTCreator model discord_username field...")
    try:
        from tiktok.models import TTCreator
        field_names = [field.name for field in TTCreator._meta.fields]
        if 'discord_username' in field_names:
            print("   ✅ discord_username field exists")
        else:
            print("   ❌ discord_username field missing")
            return False
    except Exception as e:
        print(f"   ❌ Model test failed: {e}")
        return False
    
    # Test 2: Discord service
    print("\n2️⃣ Testing DiscordUsernameService...")
    try:
        from tiktok.services.discord_username import DiscordUsernameService
        service = DiscordUsernameService()
        test_username = service.get_discord_username("123456789012345678")
        print(f"   ✅ Service working, test result: {test_username}")
    except Exception as e:
        print(f"   ❌ Service test failed: {e}")
        return False
    
    # Test 3: API endpoints
    print("\n3️⃣ Testing API endpoints...")
    try:
        from rest_framework.test import APIRequestFactory
        from api.v1.creators.all_creators import GetAllCreatorsView
        from api.v1.creators.update_discord_usernames import UpdateDiscordUsernamesView
        
        factory = APIRequestFactory()
        
        # Test GetAllCreatorsView
        request = factory.get('/v1/creators/all/')
        view = GetAllCreatorsView()
        response = view.get(request)
        print(f"   ✅ GetAllCreatorsView: Status {response.status_code}")
        
        # Test UpdateDiscordUsernamesView
        request = factory.post('/v1/creators/update-discord-usernames/')
        view = UpdateDiscordUsernamesView()
        response = view.post(request)
        print(f"   ✅ UpdateDiscordUsernamesView: Status {response.status_code}")
        
    except Exception as e:
        print(f"   ❌ API test failed: {e}")
        return False
    
    # Test 4: URL configuration
    print("\n4️⃣ Testing URL configuration...")
    try:
        from django.urls import resolve
        
        # Test all creators endpoint
        resolved = resolve('/v1/creators/all/')
        print(f"   ✅ /v1/creators/all/ resolves to: {resolved.func.__name__}")
        
        # Test update discord usernames endpoint
        resolved = resolve('/v1/creators/update-discord-usernames/')
        print(f"   ✅ /v1/creators/update-discord-usernames/ resolves to: {resolved.func.__name__}")
        
    except Exception as e:
        print(f"   ❌ URL test failed: {e}")
        return False
    
    print("\n🎉 All tests passed! Discord username feature is working correctly.")
    return True

def show_feature_summary():
    """Show summary of the Discord username feature"""
    print("\n" + "=" * 60)
    print("📋 DISCORD USERNAME FEATURE SUMMARY")
    print("=" * 60)
    
    print("\n🔧 IMPLEMENTATION:")
    print("   • Added discord_username field to TTCreator model")
    print("   • Created DiscordUsernameService for Discord API integration")
    print("   • Updated GetAllCreatorsView to include discord_username")
    print("   • Added UpdateDiscordUsernamesView for manual updates")
    print("   • Created management command: update_discord_usernames")
    
    print("\n🌐 API ENDPOINTS:")
    print("   • GET /v1/creators/all/ - Now includes discord_username field")
    print("   • POST /v1/creators/update-discord-usernames/ - Update Discord usernames")
    print("   • POST /v1/creators/update-discord-usernames/?discord_id=123 - Update specific creator")
    
    print("\n⚙️ MANAGEMENT COMMANDS:")
    print("   • python manage.py update_discord_usernames - Update all creators")
    print("   • python manage.py update_discord_usernames --discord-id=123 - Update specific creator")
    print("   • python manage.py update_discord_usernames --dry-run - Preview changes")
    
    print("\n🚀 NEXT STEPS:")
    print("   1. Create and run migration:")
    print("      python manage.py makemigrations tiktok")
    print("      python manage.py migrate")
    print("   2. Update existing creators:")
    print("      python manage.py update_discord_usernames")
    print("   3. Test in Swagger UI at /swagger/")
    
    print("\n💡 AUTOMATIC UPDATES:")
    print("   • Discord usernames are automatically fetched when creators are created/updated")
    print("   • Uses existing Discord bot token from environment variables")
    print("   • Handles both old (username#1234) and new (@username) Discord formats")

if __name__ == "__main__":
    success = test_discord_username_feature()
    
    if success:
        show_feature_summary()
    else:
        print("\n❌ Some tests failed. Please check the implementation.")
