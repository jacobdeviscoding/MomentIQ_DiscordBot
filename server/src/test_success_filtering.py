#!/usr/bin/env python
"""
Test script to verify success status filtering in daily metrics
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from datetime import date, timedelta
from tiktok.models import ShowcaseUpdate
from tiktok.services.daily_metrics import DailyMetricsService

def test_success_filtering():
    """Test that daily metrics only count successful showcase updates"""
    
    print("🧪 Testing Success Status Filtering in Daily Metrics")
    print("=" * 60)
    
    # Test with today's date
    target_date = date.today()
    print(f"📅 Testing with date: {target_date}")
    
    # Check total showcase updates vs successful ones
    print(f"\n📊 Showcase Update Analysis:")
    print("-" * 40)
    
    # All showcase updates for today
    all_updates_today = ShowcaseUpdate.objects.filter(
        created_at__date=target_date
    )
    print(f"📋 All showcase updates today: {all_updates_today.count()}")
    
    # Successful showcase updates for today (new filter)
    successful_updates_today = ShowcaseUpdate.objects.filter(
        created_at__date=target_date,
        replacement_status='COMPLETED',
        remove_api_success=True,
        add_api_success=True
    )
    print(f"✅ Successful showcase updates today: {successful_updates_today.count()}")
    
    # Show breakdown by status
    print(f"\n📊 Breakdown by Status:")
    print("-" * 30)
    
    status_counts = {}
    for update in all_updates_today:
        status = update.replacement_status
        if status not in status_counts:
            status_counts[status] = {'total': 0, 'remove_success': 0, 'add_success': 0, 'both_success': 0}
        
        status_counts[status]['total'] += 1
        if update.remove_api_success:
            status_counts[status]['remove_success'] += 1
        if update.add_api_success:
            status_counts[status]['add_success'] += 1
        if update.remove_api_success and update.add_api_success:
            status_counts[status]['both_success'] += 1
    
    for status, counts in status_counts.items():
        print(f"   {status}: {counts['total']} total")
        print(f"      Remove API Success: {counts['remove_success']}")
        print(f"      Add API Success: {counts['add_success']}")
        print(f"      Both API Success: {counts['both_success']}")
        print()
    
    # Test with last 7 days for more data
    print(f"\n📊 Last 7 Days Analysis:")
    print("-" * 30)
    
    week_ago = target_date - timedelta(days=7)
    
    all_updates_week = ShowcaseUpdate.objects.filter(
        created_at__date__gte=week_ago,
        created_at__date__lte=target_date
    )
    
    successful_updates_week = ShowcaseUpdate.objects.filter(
        created_at__date__gte=week_ago,
        created_at__date__lte=target_date,
        replacement_status='COMPLETED',
        remove_api_success=True,
        add_api_success=True
    )
    
    print(f"📋 All showcase updates (last 7 days): {all_updates_week.count()}")
    print(f"✅ Successful showcase updates (last 7 days): {successful_updates_week.count()}")
    
    if all_updates_week.count() > 0:
        success_rate = (successful_updates_week.count() / all_updates_week.count()) * 100
        print(f"📊 Success rate: {success_rate:.1f}%")
    
    # Test the daily metrics service
    print(f"\n🧪 Testing Daily Metrics Service:")
    print("-" * 40)
    
    metrics_service = DailyMetricsService()
    
    try:
        # Test metrics calculation for today
        metrics_data = metrics_service._calculate_metrics(target_date)
        
        print(f"✅ Daily Metrics Calculation Results:")
        print(f"   Total Creators: {metrics_data['total_creators']}")
        print(f"   Products Substituted (Daily): {metrics_data['daily_products_substituted']}")
        print(f"   Total Products Substituted: {metrics_data['total_products_substituted']}")
        print(f"   GMV Generated (Daily): ${metrics_data['daily_gmv']}")
        print(f"   Total GMV Generated: ${metrics_data['gmv_generated']}")
        
        # Verify the filtering worked
        expected_daily_products = successful_updates_today.count()
        actual_daily_products = metrics_data['daily_products_substituted']
        
        print(f"\n🔍 Verification:")
        print(f"   Expected daily products (manual count): {expected_daily_products}")
        print(f"   Actual daily products (metrics service): {actual_daily_products}")
        
        if expected_daily_products == actual_daily_products:
            print(f"   ✅ SUCCESS: Filtering is working correctly!")
        else:
            print(f"   ❌ ERROR: Filtering mismatch!")
        
    except Exception as e:
        print(f"❌ Error testing daily metrics service: {e}")
        import traceback
        traceback.print_exc()
    
    # Test GMV filtering consistency
    print(f"\n💰 GMV Filtering Consistency Check:")
    print("-" * 40)
    
    try:
        gmv_data = metrics_service._calculate_daily_gmv(target_date)
        
        # Count showcase updates used for GMV (should match products substituted filter)
        gmv_updates = ShowcaseUpdate.objects.filter(
            created_at__date=target_date,
            lowest_price_formatted__isnull=False,
            replacement_status='COMPLETED'
        ).exclude(lowest_price_formatted='')
        
        print(f"📊 Updates used for GMV calculation: {gmv_updates.count()}")
        print(f"📊 Updates used for Products Substituted: {successful_updates_today.count()}")
        print(f"💰 Daily GMV: ${gmv_data['daily_gmv']}")
        print(f"💰 Processed count: {gmv_data['processed_count']}")
        print(f"💰 Error count: {gmv_data['error_count']}")
        
        # Note: GMV and Products Substituted counts might differ because:
        # 1. GMV requires lowest_price_formatted to be present
        # 2. Products Substituted requires both remove_api_success AND add_api_success
        # 3. GMV only requires replacement_status='COMPLETED'
        
        print(f"\n📝 Note: GMV and Products counts may differ because:")
        print(f"   • GMV requires price data (lowest_price_formatted)")
        print(f"   • Products requires both API successes (remove + add)")
        print(f"   • Both require COMPLETED status")
        
    except Exception as e:
        print(f"❌ Error testing GMV filtering: {e}")
    
    print(f"\n" + "=" * 60)
    print("✅ Success Status Filtering Test Completed!")
    
    print(f"\n📋 Next Steps:")
    print("1. Run daily metrics collection:")
    print("   python manage.py collect_daily_metrics")
    print("2. Check that only successful updates are counted")
    print("3. Verify growth metrics are accurate")

if __name__ == "__main__":
    test_success_filtering()
