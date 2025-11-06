"""
Cleanup Yesterday's Cron Jobs

This script removes yesterday's work that was done with buggy commission rate code:
1. Remove SampleProductMatch records created yesterday
2. Remove DailyMetric records for yesterday
3. Remove ShowcaseUpdate records created yesterday
4. Remove any related data from yesterday's cron runs

Then we can re-run the cron jobs with the fixed commission rate code.
"""

import os
import django
from datetime import date, datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')
django.setup()

from tiktok.tables.sample_product_matches import SampleProductMatch
from tiktok.tables.daily_metrics import DailyMetric
from tiktok.tables.showcase_updates import ShowcaseUpdate
from tiktok.tables.sample_applications import NewSampleApplication

print("🧹 Cleaning Up Yesterday's Cron Job Data")
print("=" * 50)

# Calculate yesterday's date
yesterday = date.today() - timedelta(days=1)
print(f"🎯 Target date: {yesterday}")

# Get yesterday's date range for filtering
yesterday_start = datetime.combine(yesterday, datetime.min.time())
yesterday_end = datetime.combine(yesterday, datetime.max.time())

print(f"🕐 Time range: {yesterday_start} to {yesterday_end}")

# STEP 1: Remove SampleProductMatch records created yesterday
print(f"\n🗑️ Step 1: Removing SampleProductMatch records from {yesterday}")

sample_matches_yesterday = SampleProductMatch.objects.filter(
    created_at__date=yesterday
)

sample_matches_count = sample_matches_yesterday.count()
print(f"   Found {sample_matches_count} SampleProductMatch records to delete")

if sample_matches_count > 0:
    # Show some examples before deleting
    print("   Examples of records to be deleted:")
    for i, match in enumerate(sample_matches_yesterday[:3]):
        print(f"     #{i+1}: {match.creator} - Product {match.product_id} - Sample: {match.sample_commission_rate/100:.2f}%")
    
    confirm = input(f"\n❓ Delete {sample_matches_count} SampleProductMatch records? (y/N): ")
    if confirm.lower() == 'y':
        deleted_count = sample_matches_yesterday.delete()[0]
        print(f"   ✅ Deleted {deleted_count} SampleProductMatch records")
    else:
        print(f"   ⏭️ Skipped SampleProductMatch deletion")
else:
    print(f"   ✅ No SampleProductMatch records found for {yesterday}")

# STEP 2: Remove DailyMetric records for yesterday
print(f"\n🗑️ Step 2: Removing DailyMetric records for {yesterday}")

daily_metrics_yesterday = DailyMetric.objects.filter(
    metric_date=yesterday
)

daily_metrics_count = daily_metrics_yesterday.count()
print(f"   Found {daily_metrics_count} DailyMetric records to delete")

if daily_metrics_count > 0:
    # Show the record details
    for metric in daily_metrics_yesterday:
        print(f"     Metric ID {metric.id}: {metric.total_creators} creators, {metric.total_products_substituted} products, GMV: {metric.gmv_formatted}")
    
    confirm = input(f"\n❓ Delete {daily_metrics_count} DailyMetric records? (y/N): ")
    if confirm.lower() == 'y':
        deleted_count = daily_metrics_yesterday.delete()[0]
        print(f"   ✅ Deleted {deleted_count} DailyMetric records")
    else:
        print(f"   ⏭️ Skipped DailyMetric deletion")
else:
    print(f"   ✅ No DailyMetric records found for {yesterday}")

# STEP 3: Remove ShowcaseUpdate records created yesterday
print(f"\n🗑️ Step 3: Removing ShowcaseUpdate records from {yesterday}")

showcase_updates_yesterday = ShowcaseUpdate.objects.filter(
    created_at__date=yesterday
)

showcase_updates_count = showcase_updates_yesterday.count()
print(f"   Found {showcase_updates_count} ShowcaseUpdate records to delete")

if showcase_updates_count > 0:
    # Show some examples
    print("   Examples of records to be deleted:")
    for i, update in enumerate(showcase_updates_yesterday[:3]):
        print(f"     #{i+1}: {update.creator} - Product {update.product_id} - {update.old_commission_rate/100:.2f}% → {update.new_commission_rate/100:.2f}%")
    
    confirm = input(f"\n❓ Delete {showcase_updates_count} ShowcaseUpdate records? (y/N): ")
    if confirm.lower() == 'y':
        deleted_count = showcase_updates_yesterday.delete()[0]
        print(f"   ✅ Deleted {deleted_count} ShowcaseUpdate records")
    else:
        print(f"   ⏭️ Skipped ShowcaseUpdate deletion")
else:
    print(f"   ✅ No ShowcaseUpdate records found for {yesterday}")

# STEP 4: Remove NewSampleApplication records created yesterday (optional)
print(f"\n🗑️ Step 4: Checking NewSampleApplication records from {yesterday}")

new_sample_apps_yesterday = NewSampleApplication.objects.filter(
    created_at__date=yesterday
)

new_sample_apps_count = new_sample_apps_yesterday.count()
print(f"   Found {new_sample_apps_count} NewSampleApplication records from {yesterday}")

if new_sample_apps_count > 0:
    print("   ⚠️ These records contain the buggy commission rates from ShowcaseProduct")
    print("   Examples:")
    for i, app in enumerate(new_sample_apps_yesterday[:3]):
        if app.commission_rate:
            print(f"     #{i+1}: {app.creator} - Product {app.sample_product_id} - Commission: {app.commission_rate/100:.2f}%")
    
    confirm = input(f"\n❓ Delete {new_sample_apps_count} NewSampleApplication records? (y/N): ")
    if confirm.lower() == 'y':
        deleted_count = new_sample_apps_yesterday.delete()[0]
        print(f"   ✅ Deleted {deleted_count} NewSampleApplication records")
    else:
        print(f"   ⏭️ Skipped NewSampleApplication deletion")
else:
    print(f"   ✅ No NewSampleApplication records found for {yesterday}")

print(f"\n🎉 Cleanup Complete!")
print(f"✅ Yesterday's buggy cron job data has been cleaned up")
print(f"🚀 Now you can re-run the cron jobs with the fixed commission rate code:")
print(f"   1. Re-sync sample applications (will use fixed commission rates)")
print(f"   2. Re-run sample product matching (will use correct commission rates)")
print(f"   3. Re-run daily metrics collection (will calculate correct GMV)")
