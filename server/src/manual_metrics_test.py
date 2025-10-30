#!/usr/bin/env python
"""
Manually test the metrics calculation to see what's happening.
"""

import os
import sys
import django
from datetime import date, timedelta
from decimal import Decimal
import re

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

def manual_calculation():
    """Manually calculate metrics to debug the issue."""
    try:
        from tiktok.models import ShowcaseUpdate, SampleProductMatch, TTCreator, CampaignProduct
        
        print("🔧 Manual Metrics Calculation")
        print("=" * 40)
        
        today = date.today()
        yesterday = today - timedelta(days=1)
        
        print(f"📅 Calculating for: {today}")
        print(f"📅 Previous date: {yesterday}")
        
        # 1. Total Creators
        total_creators = TTCreator.objects.count()
        print(f"\n👥 Total Creators: {total_creators}")
        
        # 2. Total Products Substituted - CUMULATIVE
        print(f"\n🔄 Products Substituted Analysis:")
        
        # This should be CUMULATIVE (all records up to today)
        total_products_substituted = ShowcaseUpdate.objects.filter(
            created_at__date__lte=today
        ).count()
        print(f"  CUMULATIVE up to {today}: {total_products_substituted}")
        
        # For comparison, let's also check daily count
        daily_products_substituted = ShowcaseUpdate.objects.filter(
            created_at__date=today
        ).count()
        print(f"  DAILY for {today} only: {daily_products_substituted}")
        
        # And yesterday's cumulative
        yesterday_products_substituted = ShowcaseUpdate.objects.filter(
            created_at__date__lte=yesterday
        ).count()
        print(f"  CUMULATIVE up to {yesterday}: {yesterday_products_substituted}")
        
        # Calculate growth
        growth = total_products_substituted - yesterday_products_substituted
        print(f"  GROWTH: {growth} (should equal daily count: {daily_products_substituted})")
        
        # 3. Total Products in System
        total_products_in_system = CampaignProduct.objects.count()
        print(f"\n📦 Total Products in System: {total_products_in_system}")
        
        # 4. GMV Calculation - CUMULATIVE
        print(f"\n💰 GMV Analysis:")
        
        # Get all matches with prices up to today (CUMULATIVE)
        matches_cumulative = SampleProductMatch.objects.filter(
            created_at__date__lte=today,
            lowest_price_formatted__isnull=False
        ).exclude(lowest_price_formatted='')
        
        print(f"  Matches with prices (CUMULATIVE up to {today}): {matches_cumulative.count()}")
        
        # Calculate cumulative GMV
        total_gmv = Decimal('0.00')
        currency = 'USD'
        
        for match in matches_cumulative:
            try:
                price_str = match.lowest_price_formatted.strip()
                price_match = re.match(r'^([A-Z]{3})\s+([\d,]+\.?\d*)$', price_str)
                if price_match:
                    match_currency = price_match.group(1)
                    amount_str = price_match.group(2).replace(',', '')
                    amount = Decimal(amount_str)
                    
                    if match_currency == currency:
                        total_gmv += amount
            except:
                pass
        
        print(f"  CUMULATIVE GMV up to {today}: {currency} {total_gmv:,.2f}")
        
        # For comparison, calculate yesterday's GMV
        matches_yesterday = SampleProductMatch.objects.filter(
            created_at__date__lte=yesterday,
            lowest_price_formatted__isnull=False
        ).exclude(lowest_price_formatted='')
        
        yesterday_gmv = Decimal('0.00')
        for match in matches_yesterday:
            try:
                price_str = match.lowest_price_formatted.strip()
                price_match = re.match(r'^([A-Z]{3})\s+([\d,]+\.?\d*)$', price_str)
                if price_match:
                    match_currency = price_match.group(1)
                    amount_str = price_match.group(2).replace(',', '')
                    amount = Decimal(amount_str)
                    
                    if match_currency == currency:
                        yesterday_gmv += amount
            except:
                pass
        
        print(f"  CUMULATIVE GMV up to {yesterday}: {currency} {yesterday_gmv:,.2f}")
        
        gmv_growth = total_gmv - yesterday_gmv
        print(f"  GMV GROWTH: {currency} {gmv_growth:,.2f}")
        
        # Summary
        print(f"\n📊 SUMMARY:")
        print(f"  Total Products Substituted: {total_products_substituted} (cumulative)")
        print(f"  Products Substituted Growth: {growth}")
        print(f"  GMV Generated: {currency} {total_gmv:,.2f} (cumulative)")
        print(f"  GMV Growth: {currency} {gmv_growth:,.2f}")
        
        # Expected vs Current
        print(f"\n🎯 EXPECTED BEHAVIOR:")
        print(f"  If yesterday had 23 products and today has 6 new:")
        print(f"    Today's cumulative should be: 29")
        print(f"    Today's growth should be: 6")
        print(f"    Current cumulative: {total_products_substituted}")
        print(f"    Current growth: {growth}")
        
        return True
        
    except Exception as e:
        print(f"❌ Manual calculation failed: {e}")
        import traceback
        print(traceback.format_exc())
        return False

if __name__ == "__main__":
    success = manual_calculation()
    sys.exit(0 if success else 1)
