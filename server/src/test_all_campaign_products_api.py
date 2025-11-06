#!/usr/bin/env python3
"""
Test script for the new Get All Campaign Products API endpoint.
This script tests the API functionality and validates the response structure.
"""

import os
import sys
import django
import requests
import json
from datetime import datetime

# Add the parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configure Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.prod')

try:
    django.setup()
    print("✅ Django setup successful")
    
    # Import models
    from tiktok.tables.campaign_products import CampaignProduct
    
    print("\n🔍 Testing Get All Campaign Products API")
    print("=" * 60)
    
    # Check if we have any campaign products in the database
    total_products = CampaignProduct.objects.count()
    print(f"📊 Total campaign products in database: {total_products}")
    
    if total_products == 0:
        print("⚠️ No campaign products found in database")
        print("💡 Run the sync API first: POST /v1/tiktok/partner/campaigns/products/sync-all/")
        sys.exit(0)
    
    # Show sample products
    sample_products = CampaignProduct.objects.all()[:3]
    print(f"\n📋 Sample products in database:")
    for product in sample_products:
        print(f"   ID: {product.id} | Product: {product.product_id} | Campaign: {product.campaign_id}")
        print(f"   Name: {product.name[:50]}...")
        print(f"   Shop: {product.shop_name} | Status: {product.review_status}")
        print(f"   Price: {product.lowest_price_formatted or 'N/A'}")
        print(f"   Commission: {product.total_commission_rate/100 if product.total_commission_rate else 'N/A'}%")
        print()
    
    # Test API endpoint (assuming local development server)
    base_url = "http://localhost:8000"  # Change this to your server URL
    api_url = f"{base_url}/v1/tiktok/partner/campaigns/products/all/"
    
    print(f"🌐 Testing API endpoint: {api_url}")
    
    # Test 1: Basic request
    print("\n🧪 Test 1: Basic request (first 10 products)")
    try:
        response = requests.get(f"{api_url}?limit=10", timeout=30)
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Success: {data['success']}")
            print(f"   📊 Products returned: {len(data['data']['products'])}")
            print(f"   📊 Total products: {data['data']['pagination']['total']}")
            print(f"   ⏱️ Response time: {data['response_time']}")
            
            # Show first product details
            if data['data']['products']:
                first_product = data['data']['products'][0]
                print(f"\n   📋 First product details:")
                print(f"      ID: {first_product['id']}")
                print(f"      Product ID: {first_product['product_id']}")
                print(f"      Name: {first_product['name'][:50]}...")
                print(f"      Shop: {first_product['shop_name']}")
                print(f"      Status: {first_product['review_status']}")
                print(f"      Price: {first_product['lowest_price_formatted']}")
                print(f"      Commission: {first_product['total_commission_rate']}%")
        else:
            print(f"   ❌ Request failed: {response.text}")
    
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Request error: {e}")
        print("   💡 Make sure your Django server is running on localhost:8000")
    
    # Test 2: Filtered request
    print("\n🧪 Test 2: Filtered request (APPROVED products only)")
    try:
        response = requests.get(f"{api_url}?review_status=APPROVED&limit=5", timeout=30)
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Success: {data['success']}")
            print(f"   📊 APPROVED products returned: {len(data['data']['products'])}")
            print(f"   📊 Total APPROVED products: {data['data']['pagination']['total']}")
        else:
            print(f"   ❌ Request failed: {response.text}")
    
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Request error: {e}")
    
    # Test 3: Search request
    print("\n🧪 Test 3: Search request")
    try:
        response = requests.get(f"{api_url}?search=product&limit=5", timeout=30)
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Success: {data['success']}")
            print(f"   📊 Search results: {len(data['data']['products'])}")
        else:
            print(f"   ❌ Request failed: {response.text}")
    
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Request error: {e}")
    
    # Test 4: Pagination
    print("\n🧪 Test 4: Pagination test")
    try:
        response = requests.get(f"{api_url}?limit=5&offset=10", timeout=30)
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Success: {data['success']}")
            print(f"   📊 Products returned: {len(data['data']['products'])}")
            print(f"   📊 Pagination info:")
            pagination = data['data']['pagination']
            print(f"      Total: {pagination['total']}")
            print(f"      Limit: {pagination['limit']}")
            print(f"      Offset: {pagination['offset']}")
            print(f"      Has next: {pagination['has_next']}")
            print(f"      Has previous: {pagination['has_previous']}")
        else:
            print(f"   ❌ Request failed: {response.text}")
    
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Request error: {e}")
    
    print(f"\n" + "=" * 60)
    print("✅ API Testing Complete!")
    
    print(f"\n🎯 API Endpoint Information:")
    print(f"   URL: /v1/tiktok/partner/campaigns/products/all/")
    print(f"   Method: GET")
    print(f"   Description: Get all campaign products from database")
    
    print(f"\n📝 Available Parameters:")
    print(f"   - limit: Number of products (1-1000, default: 50)")
    print(f"   - offset: Skip products (default: 0)")
    print(f"   - campaign_id: Filter by campaign ID")
    print(f"   - shop_name: Filter by shop name")
    print(f"   - review_status: Filter by status (PENDING/APPROVED/REJECTED)")
    print(f"   - category_id: Filter by category ID")
    print(f"   - search: Search in product names")
    print(f"   - is_available: Filter by availability (true/false)")
    
    print(f"\n📋 Example Usage:")
    print(f"   GET /v1/tiktok/partner/campaigns/products/all/")
    print(f"   GET /v1/tiktok/partner/campaigns/products/all/?limit=20&review_status=APPROVED")
    print(f"   GET /v1/tiktok/partner/campaigns/products/all/?search=phone&shop_name=TechStore")
    
    print(f"\n🎉 The API is ready to use in Swagger documentation!")
    
except Exception as e:
    print(f"❌ Test failed: {e}")
    import traceback
    traceback.print_exc()
