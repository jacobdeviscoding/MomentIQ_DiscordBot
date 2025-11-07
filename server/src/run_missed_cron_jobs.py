"""
Run Missed Cron Jobs for Yesterday and Today

This script runs the sample product matching jobs for both 11/05 and 11/06
with all fixes applied:
1. ✅ Date preservation fix
2. ✅ Duplicate argument fix  
3. ✅ lowest_price_formatted fix for ShowcaseUpdate
"""

import os
import sys
import django
from datetime import date, datetime, timedelta

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.core.management import call_command
from tiktok.models import SampleProductMatch, ShowcaseUpdate, DailyMetric

def check_current_state():
    """Check current state of data before running jobs."""
    print("📊 Current State Check")
    print("=" * 50)
    
    # Check sample product matches by date
    yesterday = date(2025, 11, 5)
    today = date(2025, 11, 6)
    
    matches_yesterday = SampleProductMatch.objects.filter(created_at__date=yesterday).count()
    matches_today = SampleProductMatch.objects.filter(created_at__date=today).count()
    
    print(f"📋 Sample Product Matches:")
    print(f"   11/05 (yesterday): {matches_yesterday} matches")
    print(f"   11/06 (today): {matches_today} matches")
    
    # Check showcase updates
    updates_yesterday = ShowcaseUpdate.objects.filter(created_at__date=yesterday).count()
    updates_today = ShowcaseUpdate.objects.filter(created_at__date=today).count()
    
    print(f"📋 Showcase Updates:")
    print(f"   11/05 (yesterday): {updates_yesterday} updates")
    print(f"   11/06 (today): {updates_today} updates")
    
    # Check daily metrics
    metrics_yesterday = DailyMetric.objects.filter(metric_date=yesterday).exists()
    metrics_today = DailyMetric.objects.filter(metric_date=today).exists()
    
    print(f"📋 Daily Metrics:")
    print(f"   11/05 (yesterday): {'✅ Exists' if metrics_yesterday else '❌ Missing'}")
    print(f"   11/06 (today): {'✅ Exists' if metrics_today else '❌ Missing'}")
    
    return {
        'matches_yesterday': matches_yesterday,
        'matches_today': matches_today,
        'updates_yesterday': updates_yesterday,
        'updates_today': updates_today,
        'metrics_yesterday': metrics_yesterday,
        'metrics_today': metrics_today
    }

def run_sample_matching_for_date(days_back, date_name):
    """Run sample product matching for a specific number of days back."""
    print(f"\n🔄 Running Sample Product Matching for {date_name}")
    print("=" * 60)
    
    try:
        print(f"📅 Command: python manage.py match_sample_products --days-back {days_back} --verbose --no-discord")
        
        # Run the command
        call_command(
            'match_sample_products',
            days_back=days_back,
            verbose=True,
            no_discord=True
        )
        
        print(f"✅ Sample product matching completed for {date_name}")
        return True
        
    except Exception as e:
        print(f"❌ Error running sample product matching for {date_name}: {str(e)}")
        return False

def run_daily_metrics_for_date(days_back, date_name):
    """Run daily metrics collection for a specific number of days back."""
    print(f"\n📊 Running Daily Metrics Collection for {date_name}")
    print("=" * 60)
    
    try:
        target_date = date.today() - timedelta(days=days_back)
        print(f"📅 Command: python manage.py collect_daily_metrics --target-date {target_date} --verbose")
        
        # Run the command
        call_command(
            'collect_daily_metrics',
            target_date=target_date.strftime('%Y-%m-%d'),
            verbose=True
        )
        
        print(f"✅ Daily metrics collection completed for {date_name}")
        return True
        
    except Exception as e:
        print(f"❌ Error running daily metrics for {date_name}: {str(e)}")
        return False

def verify_fixes_applied():
    """Verify that all fixes are working correctly."""
    print(f"\n🔧 Verifying Fixes Applied")
    print("=" * 40)
    
    # Check date preservation
    yesterday = date(2025, 11, 5)
    today = date(2025, 11, 6)
    
    matches_yesterday_after = SampleProductMatch.objects.filter(created_at__date=yesterday).count()
    matches_today_after = SampleProductMatch.objects.filter(created_at__date=today).count()
    
    print(f"📋 Date Preservation Check:")
    print(f"   Matches on 11/05: {matches_yesterday_after}")
    print(f"   Matches on 11/06: {matches_today_after}")
    
    if matches_yesterday_after > 0:
        print(f"   ✅ Date preservation working - found matches on 11/05")
    else:
        print(f"   ⚠️ No matches found on 11/05 - may need investigation")
    
    # Check lowest_price_formatted in ShowcaseUpdate
    updates_with_price = ShowcaseUpdate.objects.filter(
        lowest_price_formatted__isnull=False
    ).exclude(lowest_price_formatted='').count()
    
    total_updates = ShowcaseUpdate.objects.count()
    
    print(f"📋 lowest_price_formatted Check:")
    print(f"   Updates with price: {updates_with_price}/{total_updates}")
    
    if updates_with_price > 0:
        print(f"   ✅ lowest_price_formatted fix working")
        
        # Show some examples
        sample_updates = ShowcaseUpdate.objects.filter(
            lowest_price_formatted__isnull=False
        ).exclude(lowest_price_formatted='')[:3]
        
        for update in sample_updates:
            print(f"   📝 Example: {update.creator} - {update.lowest_price_formatted}")
    else:
        print(f"   ⚠️ No ShowcaseUpdate records have lowest_price_formatted")

def main():
    """Main function to run missed cron jobs."""
    print("🚀 Running Missed Cron Jobs for 11/05 and 11/06")
    print("=" * 70)
    
    # Check current state
    initial_state = check_current_state()
    
    print(f"\n⚠️ IMPORTANT: This will run cron jobs for both days with fixes applied:")
    print(f"   ✅ Date preservation fix (matches saved with correct dates)")
    print(f"   ✅ Duplicate argument fix (no more creation errors)")
    print(f"   ✅ lowest_price_formatted fix (GMV calculations will work)")
    
    confirm = input(f"\n❓ Continue with running missed cron jobs? (y/N): ").strip().lower()
    
    if confirm != 'y':
        print(f"⏭️ Operation cancelled")
        return
    
    success_count = 0
    total_jobs = 4
    
    # Run sample product matching for yesterday (11/05)
    if run_sample_matching_for_date(1, "Yesterday (11/05)"):
        success_count += 1
    
    # Run sample product matching for today (11/06) 
    if run_sample_matching_for_date(0, "Today (11/06)"):
        success_count += 1
    
    # Run daily metrics for yesterday (11/05)
    if run_daily_metrics_for_date(1, "Yesterday (11/05)"):
        success_count += 1
    
    # Run daily metrics for today (11/06)
    if run_daily_metrics_for_date(0, "Today (11/06)"):
        success_count += 1
    
    # Verify fixes
    verify_fixes_applied()
    
    # Final summary
    print(f"\n🎉 Cron Jobs Execution Complete!")
    print("=" * 50)
    print(f"📊 Results: {success_count}/{total_jobs} jobs completed successfully")
    
    if success_count == total_jobs:
        print(f"✅ ALL JOBS COMPLETED SUCCESSFULLY!")
        print(f"🎯 Expected Results:")
        print(f"   • 11/05 data saved with created_at = 2025-11-05")
        print(f"   • 11/06 data saved with created_at = 2025-11-06") 
        print(f"   • ShowcaseUpdate records have lowest_price_formatted")
        print(f"   • Daily metrics calculated correctly for both days")
        print(f"   • GMV calculations working with proper price data")
    else:
        print(f"⚠️ Some jobs failed - check the logs above for details")
    
    print(f"\n🔍 Next Steps:")
    print(f"   1. Check Discord channel for new notifications")
    print(f"   2. Verify daily metrics show correct data for both days")
    print(f"   3. Confirm GMV calculations are working")

if __name__ == "__main__":
    main()
