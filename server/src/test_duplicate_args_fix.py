"""
Test Duplicate Arguments Fix

This script tests that the duplicate keyword argument issue is fixed.
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from tiktok.models import NewSampleApplication, SampleProductMatch, CampaignProduct
from tiktok.services.sample_product_matching import SampleProductMatchingService

def test_duplicate_args_fix():
    """Test that the duplicate keyword argument issue is fixed."""
    
    print("🧪 Testing Duplicate Arguments Fix")
    print("=" * 50)
    
    # Find a sample application
    sample_app = NewSampleApplication.objects.first()
    
    if not sample_app:
        print("❌ No sample applications found")
        return False
    
    print(f"🎯 Test Sample Application:")
    print(f"   ID: {sample_app.sample_application_id}")
    print(f"   Creator: {sample_app.creator}")
    print(f"   Product ID: {sample_app.sample_product_id}")
    
    # Find a matching campaign product
    campaign_product = CampaignProduct.objects.filter(
        product_id=sample_app.sample_product_id
    ).first()
    
    if not campaign_product:
        print("❌ No matching campaign product found")
        # Try with any campaign product for testing
        campaign_product = CampaignProduct.objects.first()
        if not campaign_product:
            print("❌ No campaign products found at all")
            return False
        print(f"🔄 Using different campaign product for testing: {campaign_product.product_id}")
    
    print(f"✅ Found campaign product: {campaign_product.name[:50]}...")
    
    # Delete any existing match for clean test
    existing_matches = SampleProductMatch.objects.filter(
        sample_application_id=sample_app.sample_application_id
    )
    
    if existing_matches.exists():
        print(f"🗑️ Deleting {existing_matches.count()} existing matches for clean test")
        existing_matches.delete()
    
    # Test the matching service
    print(f"\n🔧 Testing the fixed matching service...")
    matching_service = SampleProductMatchingService()
    
    try:
        # Call the internal method directly
        result = matching_service._create_or_update_match(sample_app, campaign_product)
        
        print(f"✅ SUCCESS! No duplicate argument error")
        print(f"📊 Match creation result: {result}")
        
        # Check the created match
        new_match = SampleProductMatch.objects.filter(
            sample_application_id=sample_app.sample_application_id
        ).first()
        
        if new_match:
            print(f"✅ Match created successfully!")
            print(f"   Match ID: {new_match.id}")
            print(f"   Match created_at: {new_match.created_at}")
            print(f"   Sample detected_at: {sample_app.detected_at}")
            
            # Check if dates match
            if new_match.created_at.date() == sample_app.detected_at.date():
                print(f"🎉 BONUS: Date preservation also working!")
            else:
                print(f"⚠️ Date preservation needs more work")
        
        return True
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        if "got multiple values for keyword argument" in str(e):
            print(f"🔧 Still have duplicate argument issue")
        return False

if __name__ == "__main__":
    print("🚀 Testing Duplicate Arguments Fix")
    print("=" * 60)
    
    success = test_duplicate_args_fix()
    
    if success:
        print(f"\n🎉 TEST PASSED!")
        print(f"✅ The duplicate arguments fix is working")
        print(f"🚀 You can now run: python manage.py match_sample_products --days-back 1 --verbose --no-discord")
    else:
        print(f"\n❌ TEST FAILED!")
        print(f"🔧 The fix needs more work")
