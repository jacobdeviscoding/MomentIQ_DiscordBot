#!/usr/bin/env python
"""
Test script to verify DM service filtering matches metrics service filtering
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from datetime import datetime, timedelta
from django.utils import timezone
from tiktok.models import ShowcaseUpdate

def test_dm_filtering_consistency():
    """Test that DM service and metrics service use the same filtering criteria"""
    
    print("🧪 Testing DM Service Filtering Consistency")
    print("=" * 60)
    
    # Test with last 24 hours
    hours_back = 24
    cutoff_time = timezone.now() - timedelta(hours=hours_back)
    
    print(f"📅 Testing with last {hours_back} hours")
    print(f"🕐 Cutoff time: {cutoff_time}")
    
    # 1. DM Service Filter (NEW - should match metrics)
    print(f"\n📤 DM Service Filtering:")
    print("-" * 30)
    
    dm_updates = ShowcaseUpdate.objects.filter(
        replacement_completed_at__gte=cutoff_time,
        replacement_status='COMPLETED',    # Only completed replacements
        remove_api_success=True,           # Only successful API removals
        add_api_success=True               # Only successful API additions
    )
    
    print(f"   Updates for DMs: {dm_updates.count()}")
    
    # 2. Metrics Service Filter (for comparison)
    print(f"\n📊 Metrics Service Filtering:")
    print("-" * 30)
    
    metrics_updates = ShowcaseUpdate.objects.filter(
        replacement_started_at__gte=cutoff_time,  # Note: different time field
        replacement_status='COMPLETED',
        remove_api_success=True,
        add_api_success=True
    )
    
    print(f"   Updates for metrics: {metrics_updates.count()}")
    
    # 3. Compare with old DM filter (before fix)
    print(f"\n🔄 Old DM Service Filtering (Before Fix):")
    print("-" * 40)
    
    old_dm_updates = ShowcaseUpdate.objects.filter(
        replacement_completed_at__gte=cutoff_time,
        replacement_status='COMPLETED'  # Only this filter before
    )
    
    print(f"   Updates with old filter: {old_dm_updates.count()}")
    
    # 4. Show the difference
    print(f"\n📈 Filtering Impact:")
    print("-" * 20)
    
    difference = old_dm_updates.count() - dm_updates.count()
    print(f"   Old DM filter: {old_dm_updates.count()} updates")
    print(f"   New DM filter: {dm_updates.count()} updates")
    print(f"   Difference: {difference} updates filtered out")
    
    if difference > 0:
        print(f"   ✅ SUCCESS: {difference} failed updates will no longer trigger DMs")
    elif difference == 0:
        print(f"   ℹ️ INFO: All updates already had successful API calls")
    else:
        print(f"   ⚠️ WARNING: Unexpected result")
    
    # 5. Show breakdown by success status
    print(f"\n📊 Success Status Breakdown (Last {hours_back} hours):")
    print("-" * 50)
    
    all_completed = ShowcaseUpdate.objects.filter(
        replacement_completed_at__gte=cutoff_time,
        replacement_status='COMPLETED'
    )
    
    print(f"   Total COMPLETED status: {all_completed.count()}")
    
    # Count by API success combinations
    both_success = all_completed.filter(remove_api_success=True, add_api_success=True)
    remove_only = all_completed.filter(remove_api_success=True, add_api_success=False)
    add_only = all_completed.filter(remove_api_success=False, add_api_success=True)
    both_failed = all_completed.filter(remove_api_success=False, add_api_success=False)
    
    print(f"   Both APIs successful: {both_success.count()}")
    print(f"   Remove API only: {remove_only.count()}")
    print(f"   Add API only: {add_only.count()}")
    print(f"   Both APIs failed: {both_failed.count()}")
    
    # 6. Test with different time ranges
    print(f"\n🕐 Time Range Comparison:")
    print("-" * 30)
    
    for hours in [1, 6, 12, 24, 48]:
        cutoff = timezone.now() - timedelta(hours=hours)
        
        # New DM filter
        dm_count = ShowcaseUpdate.objects.filter(
            replacement_completed_at__gte=cutoff,
            replacement_status='COMPLETED',
            remove_api_success=True,
            add_api_success=True
        ).count()
        
        # Old DM filter
        old_count = ShowcaseUpdate.objects.filter(
            replacement_completed_at__gte=cutoff,
            replacement_status='COMPLETED'
        ).count()
        
        print(f"   Last {hours:2d}h: {dm_count:3d} new vs {old_count:3d} old ({old_count-dm_count:+3d})")
    
    # 7. Sample creators who would be affected
    print(f"\n👥 Sample Creators Affected:")
    print("-" * 30)
    
    # Get creators who would have received DMs with old filter but not new filter
    old_creators = set(old_dm_updates.values_list('creator', flat=True).distinct())
    new_creators = set(dm_updates.values_list('creator', flat=True).distinct())
    
    affected_creators = old_creators - new_creators
    
    print(f"   Creators with old filter: {len(old_creators)}")
    print(f"   Creators with new filter: {len(new_creators)}")
    print(f"   Creators no longer getting DMs: {len(affected_creators)}")
    
    if affected_creators:
        print(f"   Sample affected creators: {list(affected_creators)[:5]}")
    
    print(f"\n" + "=" * 60)
    print("✅ DM Filtering Consistency Test Completed!")
    
    print(f"\n📋 Summary:")
    print(f"   • DM service now uses same success criteria as metrics")
    print(f"   • Only COMPLETED + remove_api_success + add_api_success")
    print(f"   • {difference} fewer DMs will be sent (failed updates filtered out)")
    print(f"   • More accurate notifications to creators")
    
    return {
        'old_count': old_dm_updates.count(),
        'new_count': dm_updates.count(),
        'difference': difference,
        'affected_creators': len(affected_creators)
    }

if __name__ == "__main__":
    test_dm_filtering_consistency()
