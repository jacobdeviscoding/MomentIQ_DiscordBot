#!/usr/bin/env python
"""
Test the new daily metrics calculation logic.
"""

import os
import sys
import django
from datetime import date, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

def test_new_logic():
    """Test the new calculation logic."""
    try:
        from tiktok.services.daily_metrics import DailyMetricsService
        from tiktok.models import DailyMetric
        
        print("🧪 Testing New Daily Metrics Logic")
        print("=" * 50)
        
        today = date.today()
        
        # Test the service
        service = DailyMetricsService()
        result = service.collect_daily_metrics(today)
        
        if result['success']:
            print("✅ SUCCESS!")
            print(f"📅 Date: {result['date']}")
            print(f"🆔 Metric ID: {result['metric_id']}")
            
            metrics = result['metrics']
            growth = result.get('growth', {})
            
            print(f"\n📊 METRICS:")
            print(f"  Total Creators: {metrics['total_creators']}")
            print(f"  Total Products Substituted: {metrics['total_products_substituted']} (cumulative)")
            print(f"  Total Products in System: {metrics['total_products_in_system']}")
            print(f"  Avg Products Per Creator: {metrics['avg_products_per_creator']}")
            print(f"  GMV Generated: {metrics['gmv_currency']} {metrics['gmv_generated']:,.2f} (cumulative)")
            
            print(f"\n📈 GROWTH:")
            print(f"  Creators Growth: {growth.get('creators_growth', 'N/A')}")
            print(f"  Products Substituted Growth: {growth.get('products_substituted_growth', 'N/A')} (daily new)")
            print(f"  Products in System Growth: {growth.get('products_in_system_growth', 'N/A')}")
            print(f"  GMV Growth: {growth.get('gmv_growth', 'N/A')} (daily new)")
            
            # Check the saved record
            saved_metric = DailyMetric.objects.filter(metric_date=today).first()
            if saved_metric:
                print(f"\n💾 SAVED RECORD:")
                print(f"  ID: {saved_metric.id}")
                print(f"  Date: {saved_metric.metric_date}")
                print(f"  Total Products Substituted: {saved_metric.total_products_substituted}")
                print(f"  Products Substituted Growth: {saved_metric.products_substituted_growth}")
                print(f"  GMV Generated: {saved_metric.gmv_formatted}")
                print(f"  GMV Growth: {saved_metric.gmv_growth}")
                print(f"  Status: {saved_metric.collection_status}")
            
        else:
            print("❌ FAILED!")
            print(f"Error: {result.get('error', 'Unknown error')}")
        
        return result['success']
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        print(traceback.format_exc())
        return False

if __name__ == "__main__":
    success = test_new_logic()
    sys.exit(0 if success else 1)
