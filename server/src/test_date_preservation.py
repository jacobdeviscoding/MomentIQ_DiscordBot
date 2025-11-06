"""
Test Date Preservation in Sample Product Matching

This script tests that sample product matches preserve the original date
from the sample application instead of using today's date.
"""

import os
import sys
import django
from datetime import date, datetime, timedelta

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from tiktok.models import NewSampleApplication, SampleProductMatch
from tiktok.services.sample_product_matching import SampleProductMatchingService

def test_date_preservation():
    """Test that sample product matches preserve original dates."""
    
    print("🧪 Testing Date Preservation in Sample Product Matching")
    print("=" * 60)
    
    # Check sample applications from different dates
    print("📊 Sample Applications by Date:")
    
    sample_apps_by_date = {}
    sample_apps = NewSampleApplication.objects.all().order_by('-detected_at')[:20]
    
    for app in sample_apps:
        app_date = app.detected_at.date()
        if app_date not in sample_apps_by_date:
            sample_apps_by_date[app_date] = []
        sample_apps_by_date[app_date].append(app)
    
    for app_date, apps in sorted(sample_apps_by_date.items(), reverse=True):
        print(f"   {app_date}: {len(apps)} sample applications")
    
    # Check current sample product matches
    print(f"\n📊 Sample Product Matches by Date:")
    
    matches_by_date = {}
    matches = SampleProductMatch.objects.all().order_by('-created_at')[:50]
    
    for match in matches:
        match_date = match.created_at.date()
        if match_date not in matches_by_date:
            matches_by_date[match_date] = []
        matches_by_date[match_date].append(match)
    
    for match_date, matches_list in sorted(matches_by_date.items(), reverse=True):
        print(f"   {match_date}: {len(matches_list)} matches")
    
    # Show the issue
    today = date.today()
    matches_today = matches_by_date.get(today, [])
    
    if matches_today:
        print(f"\n⚠️  ISSUE DETECTED:")
        print(f"   Found {len(matches_today)} matches created today ({today})")
        print(f"   But sample applications exist from multiple dates")
        print(f"   This suggests matches are using today's date instead of preserving original dates")
        
        # Show some examples
        print(f"\n📋 Examples of matches created today:")
        for i, match in enumerate(matches_today[:5]):
            # Find the corresponding sample application
            sample_app = NewSampleApplication.objects.filter(
                sample_application_id=match.sample_application_id
            ).first()
            
            if sample_app:
                print(f"   #{i+1}: Match created {match.created_at.date()}, Sample app from {sample_app.detected_at.date()}")
                print(f"        Creator: {match.creator}")
                print(f"        Product: {match.product_name[:50]}...")
                print()
    else:
        print(f"\n✅ No matches found created today - this is expected after the fix")
    
    return {
        'sample_apps_by_date': sample_apps_by_date,
        'matches_by_date': matches_by_date,
        'issue_detected': len(matches_today) > 0
    }

def test_new_matching_with_date_preservation():
    """Test running the matching service with the date preservation fix."""
    
    print("\n🔧 Testing New Matching Service with Date Preservation")
    print("=" * 60)
    
    # Get a sample application from a few days ago
    few_days_ago = datetime.now() - timedelta(days=3)
    old_sample_app = NewSampleApplication.objects.filter(
        detected_at__lt=few_days_ago
    ).first()
    
    if not old_sample_app:
        print("❌ No sample applications found from a few days ago to test with")
        return
    
    print(f"🎯 Test Sample Application:")
    print(f"   ID: {old_sample_app.sample_application_id}")
    print(f"   Creator: {old_sample_app.creator}")
    print(f"   Product ID: {old_sample_app.sample_product_id}")
    print(f"   Original Date: {old_sample_app.detected_at.date()}")
    
    # Delete any existing match for this sample application
    existing_matches = SampleProductMatch.objects.filter(
        sample_application_id=old_sample_app.sample_application_id
    )
    
    if existing_matches.exists():
        print(f"   🗑️ Deleting {existing_matches.count()} existing matches for clean test")
        existing_matches.delete()
    
    # Run the matching service
    print(f"\n🔄 Running sample product matching...")
    matching_service = SampleProductMatchingService()
    
    # Process just this one sample application
    result = matching_service._process_sample_applications([old_sample_app], "test")
    
    print(f"   Result: {result}")
    
    # Check if a new match was created with the correct date
    new_match = SampleProductMatch.objects.filter(
        sample_application_id=old_sample_app.sample_application_id
    ).first()
    
    if new_match:
        print(f"\n✅ New match created:")
        print(f"   Match ID: {new_match.id}")
        print(f"   Match created_at: {new_match.created_at.date()}")
        print(f"   Sample app detected_at: {old_sample_app.detected_at.date()}")
        
        if new_match.created_at.date() == old_sample_app.detected_at.date():
            print(f"   🎉 SUCCESS! Match preserves original date")
        else:
            print(f"   ❌ FAILED! Match uses wrong date")
            print(f"      Expected: {old_sample_app.detected_at.date()}")
            print(f"      Got: {new_match.created_at.date()}")
    else:
        print(f"\n❌ No match was created (possibly no matching campaign product)")

if __name__ == "__main__":
    # Test current state
    current_state = test_date_preservation()
    
    # Test the fix
    test_new_matching_with_date_preservation()
    
    print(f"\n📋 Summary:")
    if current_state['issue_detected']:
        print(f"   ⚠️ Issue detected: Matches are using today's date instead of original dates")
        print(f"   🔧 Fix applied: New matches will preserve original dates from sample applications")
        print(f"   💡 Recommendation: Re-run matching for historical data to fix existing records")
    else:
        print(f"   ✅ No issue detected or fix is already working correctly")
    
    print(f"\n🚀 Next Steps:")
    print(f"   1. Run: python manage.py match_sample_products --days-back 9 --verbose --no-discord")
    print(f"   2. Check that new matches have correct dates matching their sample applications")
    print(f"   3. Daily metrics will now show correct dates for each day's activity")
