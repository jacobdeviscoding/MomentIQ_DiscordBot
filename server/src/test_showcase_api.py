#!/usr/bin/env python
"""
Test script to verify the TikTok showcase products API is working correctly.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from integration.tiktok import CreatorAPI
from tiktok.models import TTCreator
from core.logger import logger


def test_showcase_api(discord_id: str):
    """
    Test the showcase products API for a specific creator.
    
    Args:
        discord_id: Discord ID of the creator to test
    """
    print(f"\n🧪 Testing Showcase Products API for Discord ID: {discord_id}")
    print("=" * 60)
    
    try:
        # Check if creator exists
        creator = TTCreator.objects.get(discord_id=discord_id)
        print(f"✅ Found creator: {creator.username}")
        
        # Initialize API
        creator_api = CreatorAPI()
        
        # Test the showcase products API
        print(f"\n📡 Calling get_the_showcase_products API...")
        showcase_data = creator_api.get_the_showcase_products(discord_id=discord_id)
        
        if showcase_data is None:
            print("❌ API returned None - no data found")
            return False
        
        if isinstance(showcase_data, list):
            print(f"✅ API returned list with {len(showcase_data)} products")
            
            if len(showcase_data) > 0:
                print(f"\n📋 Sample product data (first product):")
                sample_product = showcase_data[0]
                print(f"   Product ID: {sample_product.get('id', 'N/A')}")
                print(f"   Title: {sample_product.get('title', 'N/A')}")
                print(f"   Commission: {sample_product.get('commission', 'N/A')}")
                print(f"   Status: {sample_product.get('status', 'N/A')}")
                print(f"   Shop Name: {sample_product.get('shop_name', 'N/A')}")
                
                # Check commission structure
                commission = sample_product.get('commission', {})
                if isinstance(commission, dict):
                    rate = commission.get('rate')
                    print(f"   Commission Rate: {rate}")
                else:
                    print(f"   Commission (raw): {commission}")
                
                print(f"\n📊 All products summary:")
                for i, product in enumerate(showcase_data[:5], 1):  # Show first 5
                    product_id = product.get('id', 'N/A')
                    title = product.get('title', 'N/A')[:30] + "..." if len(product.get('title', '')) > 30 else product.get('title', 'N/A')
                    commission = product.get('commission', {})
                    rate = commission.get('rate') if isinstance(commission, dict) else 'N/A'
                    print(f"   {i}. ID: {product_id} | Rate: {rate} | Title: {title}")
                
                if len(showcase_data) > 5:
                    print(f"   ... and {len(showcase_data) - 5} more products")
            else:
                print("⚠️ No products found in showcase")
                
        elif isinstance(showcase_data, dict):
            print(f"✅ API returned dict: {showcase_data}")
            
            # Check if it's an error response
            if 'code' in showcase_data:
                code = showcase_data.get('code')
                message = showcase_data.get('message', 'No message')
                print(f"   Response code: {code}")
                print(f"   Message: {message}")
                
                if code == 0:
                    # Success response with data structure
                    data = showcase_data.get('data', {})
                    products = data.get('products', [])
                    print(f"   Products found: {len(products)}")
                else:
                    print(f"❌ API returned error code: {code}")
                    return False
        else:
            print(f"⚠️ Unexpected response type: {type(showcase_data)}")
            print(f"   Response: {showcase_data}")
        
        print(f"\n✅ API test completed successfully!")
        return True
        
    except TTCreator.DoesNotExist:
        print(f"❌ Creator not found for Discord ID: {discord_id}")
        print("   Make sure the creator is authenticated with TikTok first.")
        return False
    except Exception as e:
        print(f"❌ Error during API test: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main function to run the API test."""
    if len(sys.argv) != 2:
        print("Usage: python test_showcase_api.py <discord_id>")
        print("Example: python test_showcase_api.py 123456789")
        sys.exit(1)
    
    discord_id = sys.argv[1]
    success = test_showcase_api(discord_id)
    
    if success:
        print(f"\n🎉 Test passed! The showcase products API is working correctly.")
        print(f"💡 You can now run: python manage.py sync_showcase_products --discord-id {discord_id}")
    else:
        print(f"\n❌ Test failed! Please check the error messages above.")
        sys.exit(1)


if __name__ == '__main__':
    main()
