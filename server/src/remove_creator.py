#!/usr/bin/env python3
"""
Script to remove a creator from the database by Discord ID.
"""

import os
import sys
import django
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from core.models import User
from tiktok.models import TTCreator
from django.db import transaction


def remove_creator_by_discord_id(discord_id: str):
    """Remove creator and associated user by Discord ID."""
    print(f"🗑️ Removing Creator for Discord ID: {discord_id}")
    print("=" * 60)
    
    try:
        with transaction.atomic():
            # Check if user exists
            try:
                user = User.objects.get(discord_id=discord_id)
                print(f"✅ Found user: {user}")
                
                # Check if TTCreator exists
                try:
                    creator = user.tiktok_creator
                    print(f"✅ Found TTCreator: {creator}")
                    print(f"   • Username: {creator.username}")
                    print(f"   • Creator User ID: {creator.creator_user_id}")
                    print(f"   • Created: {creator.created_at}")
                    print(f"   • Updated: {creator.updated_at}")
                    
                    # Delete TTCreator
                    creator.delete()
                    print(f"✅ TTCreator deleted successfully")
                    
                except TTCreator.DoesNotExist:
                    print(f"⚠️ No TTCreator found for this user")
                
                # Delete User
                user.delete()
                print(f"✅ User deleted successfully")
                
                print(f"\n🎉 Successfully removed creator for Discord ID: {discord_id}")
                return True
                
            except User.DoesNotExist:
                print(f"⚠️ No user found with Discord ID: {discord_id}")
                return False
                
    except Exception as e:
        print(f"❌ Error removing creator: {e}")
        import traceback
        traceback.print_exc()
        return False


def verify_removal(discord_id: str):
    """Verify that the creator was removed."""
    print(f"\n🔍 Verifying Removal")
    print("=" * 30)
    
    try:
        # Check if user still exists
        try:
            user = User.objects.get(discord_id=discord_id)
            print(f"❌ User still exists: {user}")
            return False
        except User.DoesNotExist:
            print(f"✅ User successfully removed")
        
        # Check if TTCreator still exists
        try:
            creator = TTCreator.objects.get(discord_id__discord_id=discord_id)
            print(f"❌ TTCreator still exists: {creator}")
            return False
        except TTCreator.DoesNotExist:
            print(f"✅ TTCreator successfully removed")
        
        print(f"✅ Complete removal verified")
        return True
        
    except Exception as e:
        print(f"❌ Error verifying removal: {e}")
        return False


def list_all_creators():
    """List all creators in the database."""
    print(f"\n📋 All Creators in Database")
    print("=" * 40)
    
    try:
        creators = TTCreator.objects.all().select_related('discord_id')
        
        if not creators:
            print("⚠️ No creators found in database")
            return
        
        print(f"Found {creators.count()} creator(s):")
        for creator in creators:
            print(f"   • Discord ID: {creator.discord_id.discord_id}")
            print(f"     Username: {creator.username}")
            print(f"     Creator User ID: {creator.creator_user_id}")
            print(f"     Created: {creator.created_at}")
            print(f"     ---")
            
    except Exception as e:
        print(f"❌ Error listing creators: {e}")


def test_auth_verification_api(discord_id: str):
    """Test the auth verification API after removal."""
    print(f"\n🧪 Testing Auth Verification API")
    print("=" * 45)
    
    try:
        from tiktok.services.tiktok_creator import CreatorAuthService
        
        service = CreatorAuthService()
        
        # This should now return None since creator is removed
        creator_info = service.get_creator_info_by_discord_id(discord_id)
        
        if creator_info is None:
            print(f"✅ Auth verification API returns None (correct)")
            print(f"   • User should see auth link instead of 'already authorized'")
            return True
        else:
            print(f"❌ Auth verification API still returns creator info:")
            print(f"   • {creator_info}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing auth verification: {e}")
        return False


if __name__ == "__main__":
    # The Discord ID from the logs
    discord_id = "1282720847378911234"
    
    try:
        print("🗑️ Creator Removal Script")
        print("=" * 40)
        
        # List creators before removal
        list_all_creators()
        
        # Remove the creator
        success = remove_creator_by_discord_id(discord_id)
        
        if success:
            # Verify removal
            verify_removal(discord_id)
            
            # Test auth verification API
            test_auth_verification_api(discord_id)
            
            # List creators after removal
            list_all_creators()
            
            print(f"\n🎯 Next Steps:")
            print(f"✅ Creator removed successfully")
            print(f"🔄 Try the auth verification API again:")
            print(f"   GET /v1/tiktok/auth/discord-user-auth-verification/?discord_id={discord_id}")
            print(f"📝 Should now return auth link instead of 'already authorized'")
            print(f"🔗 Then try the full authorization flow again")
        else:
            print(f"\n❌ Creator removal failed")
        
    except Exception as e:
        print(f"\n❌ Script failed: {e}")
        import traceback
        traceback.print_exc()
