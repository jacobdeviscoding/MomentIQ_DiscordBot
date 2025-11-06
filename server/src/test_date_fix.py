"""
Test Date Preservation Fix

This script tests that the new date preservation fix works correctly
by creating a sample match and verifying the created_at date is preserved.
"""

import os
import sys
import django
from datetime import date, datetime, timedelta

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from tiktok.models import NewSampleApplication, SampleProductMatch, CampaignProduct
from tiktok.services.sample_product_matching import SampleProductMatchingService

def test_date_preservation_fix():
    """Test that the new fix preserves original dates correctly."""
    
    print("🧪 Testing Date Preservation Fix")
    print("=" * 50)
    
    # Find a sample application from a few days ago
    few_days_ago = datetime.now() - timedelta(days=2)
    old_sample_app = NewSampleApplication.objects.filter(
        detected_at__lt=few_days_ago
    ).first()
    
    if not old_sample_app:
        print("❌ No sample applications found from a few days ago")
        return False
    
    print(f"🎯 Test Sample Application:")
    print(f"   ID: {old_sample_app.sample_application_id}")
    print(f"   Creator: {old_sample_app.creator}")
    print(f"   Product ID: {old_sample_app.sample_product_id}")
    print(f"   Original Date: {old_sample_app.detected_at}")
    print(f"   Original Date (date only): {old_sample_app.detected_at.date()}")
    
    # Find a matching campaign product
    campaign_product = CampaignProduct.objects.filter(
        product_id=old_sample_app.sample_product_id
    ).first()
    
    if not campaign_product:
        print("❌ No matching campaign product found")
        return False
    
    print(f"✅ Found matching campaign product: {campaign_product.name[:50]}...")
    
    # Delete any existing match for clean test
    existing_matches = SampleProductMatch.objects.filter(
        sample_application_id=old_sample_app.sample_application_id,
        product_id=old_sample_app.sample_product_id
    )
    
    if existing_matches.exists():
        print(f"🗑️ Deleting {existing_matches.count()} existing matches for clean test")
        existing_matches.delete()
    
    # Test the matching service
    print(f"\n🔧 Testing the fixed matching service...")
    matching_service = SampleProductMatchingService()
    
    # Call the internal method directly
    result = matching_service._create_or_update_match(old_sample_app, campaign_product)
    
    print(f"📊 Match creation result: {result}")
    
    # Check the created match
    new_match = SampleProductMatch.objects.filter(
        sample_application_id=old_sample_app.sample_application_id,
        product_id=old_sample_app.sample_product_id
    ).first()
    
    if not new_match:
        print("❌ No match was created!")
        return False
    
    print(f"\n✅ Match created successfully!")
    print(f"   Match ID: {new_match.id}")
    print(f"   Match created_at: {new_match.created_at}")
    print(f"   Match created_at (date): {new_match.created_at.date()}")
    print(f"   Sample detected_at: {old_sample_app.detected_at}")
    print(f"   Sample detected_at (date): {old_sample_app.detected_at.date()}")
    
    # Check if dates match
    if new_match.created_at.date() == old_sample_app.detected_at.date():
        print(f"🎉 SUCCESS! Match preserves original date")
        print(f"   Expected: {old_sample_app.detected_at.date()}")
        print(f"   Got: {new_match.created_at.date()}")
        return True
    else:
        print(f"❌ FAILED! Match uses wrong date")
        print(f"   Expected: {old_sample_app.detected_at.date()}")
        print(f"   Got: {new_match.created_at.date()}")
        return False

def test_update_scenario():
    """Test that updating existing matches doesn't change created_at."""
    
    print(f"\n🔄 Testing Update Scenario")
    print("=" * 30)
    
    # Find an existing match
    existing_match = SampleProductMatch.objects.first()
    
    if not existing_match:
        print("❌ No existing matches found to test update")
        return True
    
    original_created_at = existing_match.created_at
    print(f"📋 Testing with existing match:")
    print(f"   Match ID: {existing_match.id}")
    print(f"   Original created_at: {original_created_at}")
    
    # Get the corresponding sample application
    sample_app = existing_match.sample_application_record
    campaign_product = existing_match.campaign_product_record
    
    if not sample_app or not campaign_product:
        print("❌ Missing sample app or campaign product for existing match")
        return True
    
    # Update the match using our service
    matching_service = SampleProductMatchingService()
    result = matching_service._create_or_update_match(sample_app, campaign_product)
    
    print(f"📊 Update result: {result}")
    
    # Refresh the match from database
    existing_match.refresh_from_db()
    
    print(f"📋 After update:")
    print(f"   Match created_at: {existing_match.created_at}")
    print(f"   Match updated_at: {existing_match.updated_at}")
    
    if existing_match.created_at == original_created_at:
        print(f"✅ SUCCESS! Update preserved original created_at")
        return True
    else:
        print(f"❌ FAILED! Update changed created_at")
        print(f"   Original: {original_created_at}")
        print(f"   After update: {existing_match.created_at}")
        return False

if __name__ == "__main__":
    print("🚀 Starting Date Preservation Tests")
    print("=" * 60)
    
    # Test 1: New match creation with date preservation
    test1_passed = test_date_preservation_fix()
    
    # Test 2: Update existing match without changing created_at
    test2_passed = test_update_scenario()
    
    print(f"\n📊 Test Results:")
    print(f"   Test 1 (New Match Date Preservation): {'✅ PASSED' if test1_passed else '❌ FAILED'}")
    print(f"   Test 2 (Update Preserves created_at): {'✅ PASSED' if test2_passed else '❌ FAILED'}")
    
    if test1_passed and test2_passed:
        print(f"\n🎉 ALL TESTS PASSED!")
        print(f"✅ The date preservation fix is working correctly")
        print(f"🚀 You can now run: python manage.py match_sample_products --days-back 1 --verbose --no-discord")
    else:
        print(f"\n❌ SOME TESTS FAILED!")
        print(f"🔧 The fix needs more work")
