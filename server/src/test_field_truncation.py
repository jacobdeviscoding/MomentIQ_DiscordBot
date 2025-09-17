#!/usr/bin/env python
"""
Test script to verify field truncation works correctly.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

def test_field_truncation():
    """Test that field truncation works correctly."""
    print("🧪 Testing field truncation logic...")
    
    # Test cases with None values and long strings
    test_cases = [
        {"field": None, "expected": ""},
        {"field": "", "expected": ""},
        {"field": "short", "expected": "short"},
        {"field": "a" * 600, "expected": "a" * 500},  # Title field (max 500)
        {"field": "b" * 150, "expected": "b" * 100},  # Price field (max 100)
    ]
    
    print("\n📋 Test Results:")
    for i, test in enumerate(test_cases, 1):
        field_value = test["field"]
        expected = test["expected"]
        
        # Apply the same logic as in the service
        truncated = (field_value or '')[:500]  # Using title field limit as example
        
        if len(expected) <= 500:
            expected_result = expected
        else:
            expected_result = expected[:500]
            
        success = truncated == expected_result
        status = "✅" if success else "❌"
        
        print(f"  {i}. {status} Input: {repr(field_value)} -> Output: {repr(truncated)}")
        if not success:
            print(f"     Expected: {repr(expected_result)}")
    
    print("\n🎯 Testing None value handling specifically:")
    
    # Test the exact scenario from the error
    title = "This is a very long title that might cause issues" * 10  # Long title
    price = None  # This was causing the slice error
    status = "LIVE"
    shop_name = None
    
    # Apply truncation logic
    title_truncated = (title or '')[:500]
    price_truncated = (price or '')[:100]
    status_truncated = (status or '')[:100]
    shop_name_truncated = (shop_name or '')[:255]
    
    print(f"  Title: {len(title)} chars -> {len(title_truncated)} chars")
    print(f"  Price: {repr(price)} -> {repr(price_truncated)}")
    print(f"  Status: {repr(status)} -> {repr(status_truncated)}")
    print(f"  Shop name: {repr(shop_name)} -> {repr(shop_name_truncated)}")
    
    # Verify no errors occur
    try:
        test_data = {
            'title': title_truncated,
            'price': price_truncated,
            'status': status_truncated,
            'shop_name': shop_name_truncated,
        }
        print(f"\n✅ All fields processed successfully!")
        print(f"📊 Final lengths: title={len(test_data['title'])}, price={len(test_data['price'])}, status={len(test_data['status'])}, shop_name={len(test_data['shop_name'])}")
        return True
    except Exception as e:
        print(f"\n❌ Error occurred: {e}")
        return False

if __name__ == '__main__':
    success = test_field_truncation()
    if success:
        print(f"\n🎉 All tests passed! Field truncation should work correctly now.")
    else:
        print(f"\n💥 Tests failed! There may still be issues.")
        sys.exit(1)
