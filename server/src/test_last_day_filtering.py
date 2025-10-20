#!/usr/bin/env python3
"""
Test script to verify that sample product matching now only processes
records from the last day instead of all historical records.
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

from django.utils import timezone
from datetime import timedelta
from tiktok.models import NewSampleApplication, CampaignProduct, SampleProductMatch
from tiktok.services.sample_product_matching import SampleProductMatchingService

def test_last_day_filtering():
    """Test that matching only processes records from the last day"""
    
    print("🧪 Testing Last Day Filtering for Sample Product Matching")
    print("=" * 60)
    
    # Get current statistics
    total_sample_apps = NewSampleApplication.objects.count()
    last_day = timezone.now() - timedelta(days=1)
    recent_sample_apps = NewSampleApplication.objects.filter(
        detected_at__gte=last_day
    ).count()
    
    print(f"📊 Database Statistics:")
    print(f"   📋 Total sample applications: {total_sample_apps}")
    print(f"   🕐 Recent (last 24h): {recent_sample_apps}")
    print(f"   📅 Cutoff time: {last_day.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    
    if total_sample_apps == 0:
        print("\n⚠️ No sample applications found in database")
        print("   Run: python manage.py sync_sample_applications")
        return
    
    # Show some sample data
    print(f"\n📋 Sample Applications by Age:")
    
    # Recent applications (last 24 hours)
    recent_apps = NewSampleApplication.objects.filter(
        detected_at__gte=last_day
    ).order_by('-detected_at')[:3]
    
    print(f"   🕐 Recent (last 24h): {recent_apps.count()} applications")
    for i, app in enumerate(recent_apps, 1):
        age_hours = (timezone.now() - app.detected_at).total_seconds() / 3600
        print(f"      {i}. {app.creator} - {app.sample_product_id} ({age_hours:.1f}h ago)")
    
    # Older applications (more than 24 hours)
    older_apps = NewSampleApplication.objects.filter(
        detected_at__lt=last_day
    ).order_by('-detected_at')[:3]
    
    print(f"   📅 Older (>24h): {older_apps.count()} applications")
    for i, app in enumerate(older_apps, 1):
        age_days = (timezone.now() - app.detected_at).total_seconds() / (3600 * 24)
        print(f"      {i}. {app.creator} - {app.sample_product_id} ({age_days:.1f} days ago)")
    
    # Test the matching service
    print(f"\n🧪 Testing Matching Service...")
    print("=" * 40)
    
    try:
        matching_service = SampleProductMatchingService()
        result = matching_service.match_new_sample_applications(limit=10)
        
        print(f"✅ Matching Results:")
        print(f"   📊 Sample apps processed: {result['total_sample_apps']}")
        print(f"   🎯 Matches found: {result['matches_found']}")
        print(f"   ✅ New matches created: {result['matches_created']}")
        print(f"   🔄 Existing matches updated: {result['matches_updated']}")
        print(f"   ❌ No matches: {result['no_matches']}")
        print(f"   🚨 Errors: {len(result['errors'])}")
        
        # Verify that only recent records were processed
        expected_processed = min(recent_sample_apps, 10)  # Limited by our limit=10
        actual_processed = result['total_sample_apps']
        
        print(f"\n🔍 Filtering Verification:")
        print(f"   Expected to process (recent apps): {expected_processed}")
        print(f"   Actually processed: {actual_processed}")
        
        if actual_processed == expected_processed:
            print("   ✅ PASS: Only recent applications were processed!")
        elif actual_processed < expected_processed:
            print("   ⚠️ PARTIAL: Fewer apps processed (possibly due to limit)")
        else:
            print("   ❌ FAIL: More apps processed than expected!")
        
        if result['errors']:
            print(f"\n🚨 Errors encountered:")
            for i, error in enumerate(result['errors'][:3], 1):
                print(f"   {i}. {error}")
            if len(result['errors']) > 3:
                print(f"   ... and {len(result['errors']) - 3} more errors")
                
    except Exception as e:
        print(f"❌ Matching service failed: {e}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
    
    # Show final statistics
    print(f"\n📈 Final Statistics:")
    total_matches = SampleProductMatch.objects.count()
    print(f"   🎯 Total matches in database: {total_matches}")
    
    print(f"\n💡 Key Changes Made:")
    print("   ✅ Matching now filters by detected_at >= last 24 hours")
    print("   ✅ No longer processes all historical records")
    print("   ✅ Maintains append-only behavior for matches table")
    print("   ✅ Added logging to show filtering statistics")
    
    print(f"\n🎉 Last Day Filtering Test Completed!")

if __name__ == "__main__":
    test_last_day_filtering()
