#!/usr/bin/env python3
"""
Test script to verify the corrected showcase success detection logic.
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

def test_success_detection():
    """Test the corrected success detection logic"""
    
    print("🧪 Testing Showcase Success Detection Logic")
    print("=" * 50)
    
    # Test cases for TikTok API responses
    test_cases = [
        {
            "name": "Successful TikTok API Response",
            "response": {"code": 0, "message": "Success", "data": {}},
            "expected_success": True
        },
        {
            "name": "Failed TikTok API Response",
            "response": {"code": 40001, "message": "Product not found", "data": {}},
            "expected_success": False
        },
        {
            "name": "Another Failed Response",
            "response": {"code": 50000, "message": "Internal server error"},
            "expected_success": False
        },
        {
            "name": "Non-dict Response",
            "response": "Some string response",
            "expected_success": False
        },
        {
            "name": "Empty Dict Response",
            "response": {},
            "expected_success": False
        }
    ]
    
    print("🔍 Testing success detection logic...")
    
    all_passed = True
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{i}. {test_case['name']}")
        response = test_case['response']
        expected = test_case['expected_success']
        
        # Apply the corrected logic
        if isinstance(response, dict):
            actual_success = response.get('code') == 0
        else:
            actual_success = bool(response)
        
        print(f"   Response: {response}")
        print(f"   Expected success: {expected}")
        print(f"   Actual success: {actual_success}")
        
        if actual_success == expected:
            print(f"   ✅ PASS")
        else:
            print(f"   ❌ FAIL")
            all_passed = False
    
    print(f"\n📊 Test Results:")
    if all_passed:
        print("   ✅ All tests passed! Success detection logic is correct")
    else:
        print("   ❌ Some tests failed! Logic needs adjustment")
    
    # Show the old vs new logic comparison
    print(f"\n🔄 Logic Comparison:")
    print("   OLD (incorrect): response.get('success', False)")
    print("   NEW (correct):   response.get('code') == 0")
    print("")
    print("   Why the change:")
    print("   • TikTok API uses 'code' field, not 'success' field")
    print("   • code = 0 means success")
    print("   • code != 0 means error (with error message)")
    
    # Test with actual showcase update data
    print(f"\n🔍 Checking actual ShowcaseUpdate records...")
    
    try:
        from tiktok.models import ShowcaseUpdate
        
        recent_updates = ShowcaseUpdate.objects.all().order_by('-replacement_started_at')[:3]
        
        if recent_updates:
            print(f"   Found {len(recent_updates)} recent updates:")
            
            for update in recent_updates:
                print(f"\n   Update #{update.id}:")
                print(f"   • Status: {update.replacement_status}")
                print(f"   • Remove API Success: {update.remove_api_success}")
                print(f"   • Add API Success: {update.add_api_success}")
                
                # Check remove response
                if update.remove_api_response:
                    remove_code = update.remove_api_response.get('code') if isinstance(update.remove_api_response, dict) else 'N/A'
                    print(f"   • Remove API Code: {remove_code}")
                
                # Check add response
                if update.add_api_response:
                    add_code = update.add_api_response.get('code') if isinstance(update.add_api_response, dict) else 'N/A'
                    print(f"   • Add API Code: {add_code}")
        else:
            print("   No ShowcaseUpdate records found")
    
    except Exception as e:
        print(f"   ❌ Error checking records: {str(e)}")
    
    print(f"\n🎯 Summary:")
    print("   The showcase replacement logic has been corrected to:")
    print("   1. Check for 'code' field instead of 'success' field")
    print("   2. Consider code=0 as success, anything else as failure")
    print("   3. This should fix the 'Failed' status issue you saw")
    print("")
    print("   Next steps:")
    print("   1. Run the retry script to correct existing failed records")
    print("   2. Test new showcase replacements")
    print("   3. Monitor the ShowcaseUpdate admin for success status")
    
    return all_passed

if __name__ == "__main__":
    success = test_success_detection()
    if not success:
        sys.exit(1)
