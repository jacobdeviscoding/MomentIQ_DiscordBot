#!/usr/bin/env python
"""
Debug the daily metrics calculation to understand the current behavior.
"""

import os
import sys
import django
from datetime import date, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

def debug_metrics():
    """Debug the current metrics calculation."""
    try:
        from tiktok.models import DailyMetric, ShowcaseUpdate, SampleProductMatch
        from tiktok.services.daily_metrics import DailyMetricsService
        
        print("🔍 DEBUG: Daily Metrics Calculation")
        print("=" * 50)
        
        # Check existing DailyMetric records
        print("\n📋 Existing DailyMetric Records:")
        existing_metrics = DailyMetric.objects.all().order_by('-metric_date')
        for metric in existing_metrics:
            print(f"  {metric.metric_date}: Products={metric.total_products_substituted}, GMV={metric.gmv_formatted}, Growth={metric.products_substituted_growth}")
        
        if not existing_metrics:
            print("  No existing records found.")
        
        # Check ShowcaseUpdate counts
        today = date.today()
        yesterday = today - timedelta(days=1)
        
        print(f"\n🔄 ShowcaseUpdate Analysis:")
        total_showcase_updates = ShowcaseUpdate.objects.count()
        print(f"  Total ShowcaseUpdate records: {total_showcase_updates}")
        
        showcase_up_to_yesterday = ShowcaseUpdate.objects.filter(created_at__date__lte=yesterday).count()
        print(f"  Up to {yesterday}: {showcase_up_to_yesterday}")
        
        showcase_up_to_today = ShowcaseUpdate.objects.filter(created_at__date__lte=today).count()
        print(f"  Up to {today}: {showcase_up_to_today}")
        
        showcase_today_only = ShowcaseUpdate.objects.filter(created_at__date=today).count()
        print(f"  Created today ({today}): {showcase_today_only}")
        
        # Check SampleProductMatch for GMV
        print(f"\n💰 SampleProductMatch Analysis:")
        total_matches = SampleProductMatch.objects.count()
        print(f"  Total SampleProductMatch records: {total_matches}")
        
        matches_with_price = SampleProductMatch.objects.filter(
            lowest_price_formatted__isnull=False
        ).exclude(lowest_price_formatted='').count()
        print(f"  With lowest_price_formatted: {matches_with_price}")
        
        matches_up_to_yesterday = SampleProductMatch.objects.filter(
            created_at__date__lte=yesterday,
            lowest_price_formatted__isnull=False
        ).exclude(lowest_price_formatted='').count()
        print(f"  Up to {yesterday}: {matches_up_to_yesterday}")
        
        matches_up_to_today = SampleProductMatch.objects.filter(
            created_at__date__lte=today,
            lowest_price_formatted__isnull=False
        ).exclude(lowest_price_formatted='').count()
        print(f"  Up to {today}: {matches_up_to_today}")
        
        # Test the service calculation
        print(f"\n🧮 Service Calculation Test:")
        service = DailyMetricsService()
        
        # Calculate for today
        print(f"  Calculating metrics for {today}...")
        result = service.collect_daily_metrics(today)
        
        if result['success']:
            metrics = result['metrics']
            growth = result.get('growth', {})
            
            print(f"  ✅ SUCCESS:")
            print(f"    Total Products Substituted: {metrics['total_products_substituted']}")
            print(f"    GMV Generated: {metrics['gmv_generated']}")
            print(f"    Products Substituted Growth: {growth.get('products_substituted_growth', 'N/A')}")
            print(f"    GMV Growth: {growth.get('gmv_growth', 'N/A')}")
        else:
            print(f"  ❌ FAILED: {result.get('error', 'Unknown error')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Debug failed: {e}")
        import traceback
        print(traceback.format_exc())
        return False

if __name__ == "__main__":
    success = debug_metrics()
    sys.exit(0 if success else 1)
