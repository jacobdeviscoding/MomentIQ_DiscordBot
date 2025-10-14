#!/usr/bin/env python3
"""
Test script to directly test TikTok Creator API calls.
"""

import os
import sys
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django
django.setup()

def test_creator_api():
    """Test TikTok Creator API directly"""
    
    print("🧪 Testing TikTok Creator API")
    print("=" * 50)
    
    try:
        from integration.tiktok import CreatorAPI
        from tiktok.models import ShowcaseUpdate, AffiliateLink
        
        # Get a recent failed showcase update to test with
        failed_update = ShowcaseUpdate.objects.filter(
            replacement_status='FAILED'
        ).first()
        
        if not failed_update:
            print("❌ No failed showcase updates found to test with")
            return False
        
        print(f"📋 Testing with failed update:")
        print(f"   Creator: {failed_update.creator}")
        print(f"   Discord ID: {failed_update.discord_id}")
        print(f"   Product ID: {failed_update.product_id}")
        print(f"   Product Name: {failed_update.product_name[:50]}...")
        
        # Test API initialization
        print(f"\n1️⃣ Testing API initialization...")
        try:
            creator_api = CreatorAPI()
            print("   ✅ CreatorAPI initialized successfully")
        except Exception as init_error:
            print(f"   ❌ API initialization failed: {str(init_error)}")
            return False
        
        # Test user authentication/token
        print(f"\n2️⃣ Testing user authentication...")
        try:
            # This will set the user from discord_id and check if tokens exist
            creator_api._set_user_from_discord_id(failed_update.discord_id)
            print("   ✅ User authentication successful")
            print(f"   📊 User set for Discord ID: {failed_update.discord_id}")
        except Exception as auth_error:
            print(f"   ❌ User authentication failed: {str(auth_error)}")
            print("   💡 This might be why the API calls are failing")
            print("   💡 Check if the creator has valid TikTok tokens")
            return False
        
        # Test getting showcase products first
        print(f"\n3️⃣ Testing get showcase products...")
        try:
            showcase_products = creator_api.get_showcase_products(failed_update.discord_id)
            print(f"   ✅ Get showcase products successful")
            print(f"   📊 Response type: {type(showcase_products)}")
            
            if isinstance(showcase_products, dict):
                code = showcase_products.get('code')
                print(f"   📊 Response code: {code}")
                if code == 0:
                    data = showcase_products.get('data', {})
                    products = data.get('products', [])
                    print(f"   📊 Products in showcase: {len(products)}")
                    
                    # Check if our target product is in showcase
                    target_product_in_showcase = any(
                        p.get('product_id') == failed_update.product_id 
                        for p in products
                    )
                    print(f"   📊 Target product in showcase: {target_product_in_showcase}")
                else:
                    print(f"   ❌ Get showcase products failed with code: {code}")
                    print(f"   📊 Message: {showcase_products.get('message', 'No message')}")
            
        except Exception as showcase_error:
            print(f"   ❌ Get showcase products failed: {str(showcase_error)}")
        
        # Test remove product API call
        print(f"\n4️⃣ Testing remove product API call...")
        try:
            remove_result = creator_api.remove_the_showcase_product(
                discord_id=failed_update.discord_id,
                product_ids=[failed_update.product_id]
            )
            print(f"   ✅ Remove API call completed")
            print(f"   📊 Result type: {type(remove_result)}")
            print(f"   📊 Result: {remove_result}")
            
            if isinstance(remove_result, dict):
                code = remove_result.get('code')
                message = remove_result.get('message', 'No message')
                print(f"   📊 Code: {code}")
                print(f"   📊 Message: {message}")
                
                if code == 0:
                    print("   ✅ Remove operation successful!")
                else:
                    print(f"   ❌ Remove operation failed with code: {code}")
            
        except Exception as remove_error:
            print(f"   ❌ Remove API call failed: {str(remove_error)}")
            print(f"   📊 Error type: {type(remove_error).__name__}")
            import traceback
            traceback.print_exc()
        
        # Test add product API call (if we have an affiliate link)
        if failed_update.affiliate_link_record:
            print(f"\n5️⃣ Testing add product API call...")
            affiliate_link = failed_update.affiliate_link_record.affiliate_link
            print(f"   📊 Affiliate link: {affiliate_link[:100]}...")
            
            try:
                add_result = creator_api.add_product_to_showcase(
                    affiliate_link,  # Pass as first positional parameter
                    failed_update.discord_id  # Pass discord_id as second parameter
                )
                print(f"   ✅ Add API call completed")
                print(f"   📊 Result type: {type(add_result)}")
                print(f"   📊 Result: {add_result}")
                
                if isinstance(add_result, dict):
                    code = add_result.get('code')
                    message = add_result.get('message', 'No message')
                    print(f"   📊 Code: {code}")
                    print(f"   📊 Message: {message}")
                    
                    if code == 0:
                        print("   ✅ Add operation successful!")
                    else:
                        print(f"   ❌ Add operation failed with code: {code}")
                
            except Exception as add_error:
                print(f"   ❌ Add API call failed: {str(add_error)}")
                print(f"   📊 Error type: {type(add_error).__name__}")
                import traceback
                traceback.print_exc()
        
        print(f"\n📊 API Test Summary:")
        print("   If you see exceptions above, that explains why the showcase")
        print("   replacements are failing. Common issues:")
        print("   • Creator authentication tokens expired/invalid")
        print("   • Product not actually in showcase (can't remove)")
        print("   • Invalid affiliate link format")
        print("   • TikTok API rate limiting or temporary issues")
        print("   • Network connectivity issues")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_creator_api()
    if not success:
        sys.exit(1)
