"""
Verify Fixed Cron Jobs

This script verifies that the re-run cron jobs worked correctly with the fixed commission rate code.
"""

import os
import django
from datetime import date, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')
django.setup()

from tiktok.tables.sample_product_matches import SampleProductMatch
from tiktok.tables.daily_metrics import DailyMetric
from tiktok.tables.showcase_updates import ShowcaseUpdate
from tiktok.tables.campaign_products import CampaignProduct

print("🔍 Verifying Fixed Cron Jobs Results")
print("=" * 50)

# Calculate yesterday's date
yesterday = date.today() - timedelta(days=1)
print(f"🎯 Target date: {yesterday}")

# Test case data for commission rate verification
test_discord_id = "712070762927751178"
test_product_id = "1729439279744914098"

# STEP 1: Verify SampleProductMatch records have correct commission rates
print(f"\n📊 Step 1: Verifying SampleProductMatch commission rates")

sample_matches_yesterday = SampleProductMatch.objects.filter(
    created_at__date=yesterday
)

print(f"   Found {sample_matches_yesterday.count()} SampleProductMatch records from {yesterday}")

if sample_matches_yesterday.exists():
    print("   Sample of commission rates:")
    for i, match in enumerate(sample_matches_yesterday[:5]):
        print(f"     #{i+1}: {match.creator} - Product {match.product_id}")
        print(f"          Sample commission: {match.sample_commission_rate} ({match.sample_commission_rate/100:.2f}%)")
        print(f"          Campaign commission: {match.campaign_total_commission_rate} ({match.campaign_total_commission_rate/100:.2f}%)")

# STEP 2: Check the specific test case
print(f"\n🎯 Step 2: Checking specific test case")
print(f"   Discord ID: {test_discord_id}")
print(f"   Product ID: {test_product_id}")

# Check if there's a new SampleProductMatch for the test case
test_sample_match = SampleProductMatch.objects.filter(
    discord_id=test_discord_id,
    product_id=test_product_id,
    created_at__date=yesterday
).first()

if test_sample_match:
    print(f"   ✅ Found new SampleProductMatch record:")
    print(f"     Sample commission: {test_sample_match.sample_commission_rate} ({test_sample_match.sample_commission_rate/100:.2f}%)")
    print(f"     Campaign commission: {test_sample_match.campaign_total_commission_rate} ({test_sample_match.campaign_total_commission_rate/100:.2f}%)")
    
    # Check if it matches the calculated commission rate from CampaignProduct
    campaign_product = CampaignProduct.objects.filter(product_id=test_product_id).first()
    if campaign_product and hasattr(campaign_product, 'calculated_commission_rate'):
        expected_rate = campaign_product.calculated_commission_rate
        actual_rate = test_sample_match.sample_commission_rate
        
        if actual_rate == expected_rate:
            print(f"     🎉 SUCCESS! Commission rate matches calculated rate: {expected_rate/100:.2f}%")
        else:
            print(f"     ❌ MISMATCH! Expected: {expected_rate/100:.2f}%, Got: {actual_rate/100:.2f}%")
    else:
        print(f"     ⚠️ Cannot verify - no calculated commission rate found in CampaignProduct")
else:
    print(f"   ❌ No new SampleProductMatch found for test case")

# STEP 3: Verify ShowcaseUpdate records
print(f"\n🔄 Step 3: Verifying ShowcaseUpdate records")

showcase_updates_yesterday = ShowcaseUpdate.objects.filter(
    created_at__date=yesterday
)

showcase_count = showcase_updates_yesterday.count()
print(f"   Found {showcase_count} ShowcaseUpdate records from {yesterday}")

if showcase_count > 0:
    # Calculate total GMV from showcase updates
    total_gmv = 0
    valid_prices = 0
    
    for update in showcase_updates_yesterday:
        if update.lowest_price_formatted:
            try:
                # Parse price (e.g., "USD 25.99")
                import re
                price_match = re.match(r'^[A-Z]{3}\s+([\d,]+\.?\d*)', update.lowest_price_formatted.strip())
                if price_match:
                    amount_str = price_match.group(1).replace(',', '')
                    amount = float(amount_str)
                    total_gmv += amount
                    valid_prices += 1
            except:
                pass
    
    print(f"   📊 ShowcaseUpdate GMV calculation:")
    print(f"     Total updates: {showcase_count}")
    print(f"     Updates with valid prices: {valid_prices}")
    print(f"     Total GMV: ${total_gmv:.2f}")

# STEP 4: Verify DailyMetric record
print(f"\n📊 Step 4: Verifying DailyMetric record")

daily_metric = DailyMetric.objects.filter(metric_date=yesterday).first()

if daily_metric:
    print(f"   ✅ Found DailyMetric record for {yesterday}:")
    print(f"     Total creators: {daily_metric.total_creators}")
    print(f"     Total products substituted: {daily_metric.total_products_substituted}")
    print(f"     Products substituted growth: {daily_metric.products_substituted_growth}")
    print(f"     GMV formatted: {daily_metric.gmv_formatted}")
    print(f"     GMV growth: {daily_metric.gmv_growth}")
    
    # Verify the growth values match ShowcaseUpdate data
    if showcase_count > 0:
        if daily_metric.products_substituted_growth == showcase_count:
            print(f"     ✅ Products substituted growth matches ShowcaseUpdate count")
        else:
            print(f"     ❌ Products substituted growth mismatch: {daily_metric.products_substituted_growth} vs {showcase_count}")
        
        if valid_prices > 0 and abs(daily_metric.gmv_growth - total_gmv) < 0.01:
            print(f"     ✅ GMV growth matches ShowcaseUpdate total")
        else:
            print(f"     ❌ GMV growth mismatch: {daily_metric.gmv_growth} vs {total_gmv:.2f}")
    
else:
    print(f"   ❌ No DailyMetric record found for {yesterday}")

print(f"\n🎉 Verification Complete!")
print(f"✅ Check the results above to confirm the fix worked correctly")
print(f"🔍 Key things to verify:")
print(f"   1. SampleProductMatch records have correct commission rates (from CampaignProduct)")
print(f"   2. ShowcaseUpdate records were created for higher commission products")
print(f"   3. DailyMetric growth values match ShowcaseUpdate data")
print(f"   4. The test case (Discord ID: {test_discord_id}) shows correct commission rate")
