"""
Re-run Yesterday's Cron Jobs with Fixed Code

This script re-runs yesterday's cron jobs with the fixed commission rate code:
1. Re-sync sample applications for all creators (with fixed commission rates)
2. Re-run sample product matching (with correct commission rates)
3. Re-run daily metrics collection (with correct GMV calculation)
"""

import os
import django
from datetime import date, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')
django.setup()

from tiktok.services.sample_applications import SampleApplicationService
from tiktok.services.sample_product_matching import SampleProductMatchingService
from tiktok.services.daily_metrics import DailyMetricsService
from tiktok.tables.creators import TTCreator

print("🚀 Re-running Yesterday's Cron Jobs with Fixed Code")
print("=" * 60)

# Calculate yesterday's date
yesterday = date.today() - timedelta(days=1)
print(f"🎯 Target date: {yesterday}")

# STEP 1: Re-sync sample applications for all creators
print(f"\n📱 Step 1: Re-syncing sample applications for all creators")
print(f"   This will use the FIXED commission rate lookup from CampaignProduct table")

sample_app_service = SampleApplicationService()

# Get all active creators
creators = TTCreator.objects.all()
print(f"   Found {creators.count()} creators to sync")

successful_syncs = 0
failed_syncs = 0

for i, creator in enumerate(creators):
    try:
        print(f"   [{i+1}/{creators.count()}] Syncing {creator.username} ({creator.discord_id.discord_id})")
        
        # Sync sample applications (this will use the fixed commission rate lookup)
        result = sample_app_service.sync_sample_applications_for_creator(
            discord_id=creator.discord_id.discord_id
        )
        
        if result.get('success'):
            successful_syncs += 1
            new_count = result.get('new_saved_count', 0)
            if new_count > 0:
                print(f"     ✅ Success: {new_count} new sample applications")
            else:
                print(f"     ✅ Success: No new applications")
        else:
            failed_syncs += 1
            print(f"     ❌ Failed: {result.get('message', 'Unknown error')}")
            
    except Exception as e:
        failed_syncs += 1
        print(f"     ❌ Error: {e}")

print(f"\n📊 Sample Applications Sync Results:")
print(f"   ✅ Successful: {successful_syncs}")
print(f"   ❌ Failed: {failed_syncs}")

# STEP 2: Re-run sample product matching
print(f"\n🔗 Step 2: Re-running sample product matching")
print(f"   This will use the FIXED commission rates from Step 1")

matching_service = SampleProductMatchingService()

try:
    # Run sample product matching for yesterday's data
    result = matching_service.match_sample_products_daily()
    
    if result.get('success'):
        print(f"   ✅ Sample product matching completed successfully")
        print(f"   📊 Results:")
        print(f"     - Total matches: {result.get('total_matches', 0)}")
        print(f"     - New matches: {result.get('new_matches', 0)}")
        print(f"     - Showcase updates: {result.get('showcase_updates', 0)}")
    else:
        print(f"   ❌ Sample product matching failed: {result.get('message', 'Unknown error')}")
        
except Exception as e:
    print(f"   ❌ Error during sample product matching: {e}")

# STEP 3: Re-run daily metrics collection
print(f"\n📊 Step 3: Re-running daily metrics collection for {yesterday}")
print(f"   This will calculate the CORRECT GMV from ShowcaseUpdate records")

metrics_service = DailyMetricsService()

try:
    # Collect daily metrics for yesterday
    result = metrics_service.collect_daily_metrics(target_date=yesterday)
    
    if result.get('success'):
        print(f"   ✅ Daily metrics collection completed successfully")
        print(f"   📊 Results:")
        
        metric_data = result.get('metric_data', {})
        print(f"     - Total creators: {metric_data.get('total_creators', 0)}")
        print(f"     - Total products substituted: {metric_data.get('total_products_substituted', 0)}")
        print(f"     - Products substituted growth: {metric_data.get('products_substituted_growth', 0)}")
        print(f"     - GMV formatted: {metric_data.get('gmv_formatted', 'N/A')}")
        print(f"     - GMV growth: {metric_data.get('gmv_growth', 0)}")
        
    else:
        print(f"   ❌ Daily metrics collection failed: {result.get('message', 'Unknown error')}")
        
except Exception as e:
    print(f"   ❌ Error during daily metrics collection: {e}")

print(f"\n🎉 Re-run Complete!")
print(f"✅ All cron jobs have been re-executed with the fixed commission rate code")
print(f"🔍 Check the results above to verify everything worked correctly")
print(f"📊 The daily metrics should now show the correct GMV growth values")

# Final verification
print(f"\n🔍 Final Verification:")
print(f"   Check the daily metrics for {yesterday} to confirm:")
print(f"   1. Products substituted growth > 0 (should match ShowcaseUpdate count)")
print(f"   2. GMV growth > 0 (should match sum of ShowcaseUpdate prices)")
print(f"   3. Commission rates in SampleProductMatch should now be correct")
