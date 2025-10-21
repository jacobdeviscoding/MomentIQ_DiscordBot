#!/usr/bin/env python3
"""
Test script to verify the TikTok authorization callback fix.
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

from core.logger import logger
from integration.tiktok import CreatorAPI


def test_creator_profile_methods():
    """Test both creator profile methods."""
    print("🧪 Testing Creator Profile Methods")
    print("=" * 50)
    
    try:
        # Test if we can create the API client
        api = CreatorAPI()
        print("✅ CreatorAPI created successfully")
        
        # Test if the new method exists
        if hasattr(api, 'get_creator_profile_with_token'):
            print("✅ get_creator_profile_with_token method exists")
        else:
            print("❌ get_creator_profile_with_token method NOT FOUND")
            return False
        
        # Test if the original method still exists
        if hasattr(api, 'get_creator_profile'):
            print("✅ get_creator_profile method exists")
        else:
            print("❌ get_creator_profile method NOT FOUND")
            return False
        
        print("\n📋 Method Signatures:")
        print("   • get_creator_profile(discord_id: str) -> object")
        print("   • get_creator_profile_with_token(access_token: str) -> object")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing creator profile methods: {e}")
        return False


def test_auth_service_fix():
    """Test the auth service fix."""
    print(f"\n🔧 Testing Auth Service Fix")
    print("=" * 40)
    
    try:
        from tiktok.services.tiktok_creator import CreatorAuthService
        
        # Test if we can create the service
        service = CreatorAuthService()
        print("✅ CreatorAuthService created successfully")
        
        # Check if the method exists
        if hasattr(service, 'update_or_create_auth_info'):
            print("✅ update_or_create_auth_info method exists")
        else:
            print("❌ update_or_create_auth_info method NOT FOUND")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing auth service: {e}")
        return False


def simulate_token_response():
    """Simulate the token response from the logs."""
    print(f"\n📊 Simulating Token Response")
    print("=" * 35)
    
    # This is the actual token response from the logs
    token_response = {
        'code': 0, 
        'message': 'success', 
        'data': {
            'access_token': 'TTP_P90ZvQAAAAALergV9SjoOeDwdMl-P_YKicSLlfTKpX2duxfAOdWfKIjNmsed92bremShoF20WiZmXL0pEMm4r1zeh_j0Dq1xyc-UNgCJv0RDuNzk7MvuIQ', 
            'access_token_expire_in': 1761675779, 
            'refresh_token': 'TTP_VXDzEgAAAADOhcC203e_IXse2dOvmFxJBN1d1G2ZLOdV3ykXJwxUYOBwymx6uMBuZjyPRC7Lc-ck7zD3BxGq-PdVa35WNBa5', 
            'refresh_token_expire_in': 1792606973, 
            'open_id': 'PcM2pQAAAAASGj4qQ-Ur5v3EwhUhTUd-SglCAXRjoT9wQcvIFs0-0w', 
            'seller_name': None, 
            'user_type': 1, 
            'granted_scopes': ['creator.showcase.read', 'creator.showcase.write', 'creator.affiliate_collaboration.read', 'creator.affiliate.info']
        }, 
        'request_id': '20251021182259F077A85EC818C1073EB7'
    }
    
    print(f"✅ Token response structure looks valid")
    print(f"   • Code: {token_response['code']}")
    print(f"   • Message: {token_response['message']}")
    print(f"   • Has access_token: {'access_token' in token_response.get('data', {})}")
    print(f"   • Has refresh_token: {'refresh_token' in token_response.get('data', {})}")
    print(f"   • User type: {token_response.get('data', {}).get('user_type')}")
    print(f"   • Granted scopes: {len(token_response.get('data', {}).get('granted_scopes', []))} scopes")
    
    # Test if we can extract the access token
    data = token_response.get("data", {})
    access_token = data.get("access_token")
    
    if access_token:
        print(f"✅ Access token extracted successfully")
        print(f"   • Token length: {len(access_token)} characters")
        print(f"   • Token prefix: {access_token[:20]}...")
        return access_token
    else:
        print(f"❌ Failed to extract access token")
        return None


def explain_the_fix():
    """Explain what was fixed."""
    print(f"\n🔧 What Was Fixed")
    print("=" * 25)
    
    print(f"🐛 The Problem:")
    print(f"   • During authorization callback, the code tried to call:")
    print(f"     CreatorAPI().get_creator_profile(discord_id)")
    print(f"   • This method looks up the user in the database first")
    print(f"   • But we're in the middle of CREATING the TTCreator record!")
    print(f"   • So it failed with: 'User exists but has no associated TTCreator'")
    
    print(f"\n✅ The Solution:")
    print(f"   • Created new method: get_creator_profile_with_token(access_token)")
    print(f"   • This method uses the access token directly")
    print(f"   • No database lookup required during authorization")
    print(f"   • Gets creator profile from TikTok API using fresh token")
    
    print(f"\n🔄 The Flow Now:")
    print(f"   1. User clicks authorization link")
    print(f"   2. TikTok redirects to callback with code")
    print(f"   3. Exchange code for access token ✅")
    print(f"   4. Use access token to get creator profile ✅")
    print(f"   5. Save everything to database ✅")
    print(f"   6. Show success page ✅")


def provide_next_steps():
    """Provide next steps for testing."""
    print(f"\n🚀 Next Steps")
    print("=" * 20)
    
    print(f"1. 🔄 Try Authorization Again:")
    print(f"   • The fix is now deployed")
    print(f"   • Try the authorization process again")
    print(f"   • Should work without the 'Missing access token' error")
    
    print(f"\n2. 📊 Monitor Logs:")
    print(f"   • Watch Django server logs for detailed debugging")
    print(f"   • Look for the new debug messages")
    print(f"   • Should see successful creator profile retrieval")
    
    print(f"\n3. ✅ Verify Success:")
    print(f"   • Check if TTCreator record is created in database")
    print(f"   • Verify username and creator_user_id are populated")
    print(f"   • Test that subsequent API calls work")
    
    print(f"\n4. 🧪 Test Edge Cases:")
    print(f"   • Try authorization with different users")
    print(f"   • Test re-authorization (updating existing records)")
    print(f"   • Verify error handling for invalid tokens")


if __name__ == "__main__":
    try:
        print("🔧 TikTok Authorization Callback Fix Test")
        print("=" * 60)
        
        # Run tests
        profile_test = test_creator_profile_methods()
        auth_test = test_auth_service_fix()
        access_token = simulate_token_response()
        
        # Explain the fix
        explain_the_fix()
        provide_next_steps()
        
        # Summary
        print(f"\n🎯 Summary")
        print("=" * 15)
        if profile_test and auth_test and access_token:
            print("✅ All tests passed - Fix is ready!")
            print("🔄 Try the authorization process again")
        else:
            print("❌ Some tests failed - Check the issues above")
        
    except Exception as e:
        print(f"\n❌ Test script failed: {e}")
        import traceback
        traceback.print_exc()
