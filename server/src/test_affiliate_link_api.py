#!/usr/bin/env python3
"""
Test script for the Generate Affiliate Link API endpoint.
"""

import requests
import json
from datetime import datetime

# API Configuration
BASE_URL = "http://localhost:8000"  # Adjust if your server runs on different port
API_ENDPOINT = f"{BASE_URL}/v1/tiktok/partner/campaigns/products/generate-affiliate-link/"

def test_generate_affiliate_link():
    """Test the generate affiliate link API endpoint"""
    
    print("🧪 Testing Generate Affiliate Link API")
    print("=" * 50)
    
    # Test data - you can modify these values
    test_data = {
        "campaign_id": "7373988288167036678",
        "product_id": "1730064726487763199", 
        "creator_commission_rate": 2200,  # 22.00%
        "creator": "test_creator_api",
        "discord_id": "123456789012345678",
        "save_to_database": True
    }
    
    print(f"📋 Test Data:")
    print(f"   Campaign ID: {test_data['campaign_id']}")
    print(f"   Product ID: {test_data['product_id']}")
    print(f"   Commission Rate: {test_data['creator_commission_rate']} ({test_data['creator_commission_rate']/100:.2f}%)")
    print(f"   Creator: {test_data['creator']}")
    print(f"   Save to DB: {test_data['save_to_database']}")
    
    print(f"\n🔗 Making API request to: {API_ENDPOINT}")
    
    try:
        # Make the API request
        response = requests.post(
            API_ENDPOINT,
            json=test_data,
            headers={
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            timeout=30
        )
        
        print(f"📊 Response Status: {response.status_code}")
        print(f"⏱️  Response Time: {response.elapsed.total_seconds():.2f}s")
        
        # Parse response
        try:
            response_data = response.json()
            print(f"\n📄 Response Data:")
            print(json.dumps(response_data, indent=2))
            
            if response.status_code == 200:
                print(f"\n✅ SUCCESS! Affiliate link generated:")
                
                data = response_data.get('data', {})
                print(f"   🔗 Affiliate Link: {data.get('affiliate_link', 'N/A')[:80]}...")
                print(f"   🆔 Link ID: {data.get('link_id', 'N/A')}")
                print(f"   💰 Commission: {data.get('commission_percentage', 'N/A')}")
                print(f"   ⏱️  API Response Time: {response_data.get('api_response_time', 'N/A')}")
                print(f"   📅 Generated At: {response_data.get('generated_at', 'N/A')}")
                
                if data.get('database_record_id'):
                    print(f"   💾 Database Record ID: {data.get('database_record_id')}")
                    print(f"   ✅ Link saved to database successfully!")
                
            else:
                print(f"\n❌ API Error:")
                error_msg = response_data.get('error', 'Unknown error')
                print(f"   Error: {error_msg}")
                
        except json.JSONDecodeError:
            print(f"\n❌ Failed to parse JSON response:")
            print(f"   Raw response: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print(f"\n❌ Connection Error:")
        print(f"   Could not connect to {BASE_URL}")
        print(f"   Make sure your Django server is running:")
        print(f"   python manage.py runserver")
        
    except requests.exceptions.Timeout:
        print(f"\n❌ Timeout Error:")
        print(f"   Request took longer than 30 seconds")
        print(f"   This might indicate TikTok API issues")
        
    except Exception as e:
        print(f"\n❌ Unexpected Error: {str(e)}")

def test_validation_errors():
    """Test API validation with invalid data"""
    
    print(f"\n🧪 Testing API Validation")
    print("=" * 50)
    
    # Test cases for validation
    test_cases = [
        {
            "name": "Missing campaign_id",
            "data": {
                "product_id": "1730064726487763199",
                "creator_commission_rate": 2200
            },
            "expected_error": "Missing required field: campaign_id"
        },
        {
            "name": "Missing product_id", 
            "data": {
                "campaign_id": "7373988288167036678",
                "creator_commission_rate": 2200
            },
            "expected_error": "Missing required field: product_id"
        },
        {
            "name": "Missing commission rate",
            "data": {
                "campaign_id": "7373988288167036678",
                "product_id": "1730064726487763199"
            },
            "expected_error": "Missing required field: creator_commission_rate"
        },
        {
            "name": "Invalid commission rate (too low)",
            "data": {
                "campaign_id": "7373988288167036678",
                "product_id": "1730064726487763199",
                "creator_commission_rate": 50  # Below minimum of 100
            },
            "expected_error": "creator_commission_rate must be between 100"
        },
        {
            "name": "Invalid commission rate (too high)",
            "data": {
                "campaign_id": "7373988288167036678", 
                "product_id": "1730064726487763199",
                "creator_commission_rate": 6000  # Above maximum of 5000
            },
            "expected_error": "creator_commission_rate must be between 100"
        }
    ]
    
    for test_case in test_cases:
        print(f"\n📋 Testing: {test_case['name']}")
        
        try:
            response = requests.post(
                API_ENDPOINT,
                json=test_case['data'],
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 400:
                response_data = response.json()
                error_msg = response_data.get('error', '')
                
                if test_case['expected_error'] in error_msg:
                    print(f"   ✅ Validation working: {error_msg}")
                else:
                    print(f"   ⚠️  Unexpected error: {error_msg}")
            else:
                print(f"   ❌ Expected 400 status, got {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ Test failed: {str(e)}")

def print_swagger_info():
    """Print information about accessing the API in Swagger"""
    
    print(f"\n📚 Swagger Documentation")
    print("=" * 50)
    print(f"🌐 Swagger UI: {BASE_URL}/swagger/")
    print(f"📖 API Docs: {BASE_URL}/redoc/")
    print(f"\n🔍 In Swagger UI, look for:")
    print(f"   • Section: '🔗 Affiliate Links'")
    print(f"   • Endpoint: 'POST /v1/tiktok/partner/campaigns/products/generate-affiliate-link/'")
    print(f"   • Operation: '🔗 Generate Affiliate Link'")
    
    print(f"\n📋 Example Request Body for Swagger:")
    example_request = {
        "campaign_id": "7373988288167036678",
        "product_id": "1730064726487763199",
        "creator_commission_rate": 2200,
        "creator": "john_creator",
        "discord_id": "123456789012345678",
        "save_to_database": True
    }
    print(json.dumps(example_request, indent=2))
    
    print(f"\n💡 Tips for Testing in Swagger:")
    print(f"   1. Click 'Try it out' button")
    print(f"   2. Modify the request body with your test data")
    print(f"   3. Click 'Execute' to test the API")
    print(f"   4. Check the response for the generated affiliate link")
    print(f"   5. If save_to_database=true, check Django admin for the record")

if __name__ == "__main__":
    print(f"🚀 Affiliate Link API Test Suite")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Test the main functionality
    test_generate_affiliate_link()
    
    # Test validation
    test_validation_errors()
    
    # Show Swagger info
    print_swagger_info()
    
    print(f"\n🎉 Test suite completed!")
    print(f"\n📋 Next Steps:")
    print(f"   1. If tests passed: API is working correctly")
    print(f"   2. If tests failed: Check Django server logs for errors")
    print(f"   3. Test in Swagger UI: {BASE_URL}/swagger/")
    print(f"   4. Check database records if save_to_database=true")
    print(f"   5. Verify TikTok Partner API authentication is configured")
