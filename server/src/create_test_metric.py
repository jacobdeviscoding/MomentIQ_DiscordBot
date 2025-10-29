#!/usr/bin/env python
"""
Create a test DailyMetric record to verify the model works.
"""

import os
import sys
import django
from datetime import date
from decimal import Decimal

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

def create_test_metric():
    """Create a test DailyMetric record."""
    try:
        from tiktok.models import DailyMetric
        
        # Check if a record for today already exists
        today = date.today()
        existing = DailyMetric.objects.filter(metric_date=today).first()
        
        if existing:
            print(f"✅ DailyMetric record for {today} already exists:")
            print(f"  ID: {existing.id}")
            print(f"  Total Creators: {existing.total_creators}")
            print(f"  Total Products Substituted: {existing.total_products_substituted}")
            print(f"  GMV: {existing.gmv_formatted}")
            print(f"  Status: {existing.collection_status}")
            return existing
        
        # Create a test record
        test_metric = DailyMetric.objects.create(
            metric_date=today,
            total_creators=100,
            total_products_substituted=500,
            total_products_in_system=2000,
            avg_products_per_creator=Decimal('5.00'),
            gmv_generated=Decimal('50000.00'),
            gmv_currency='USD',
            collection_status='SUCCESS',
            collection_notes='Test record created manually'
        )
        
        print(f"✅ Created test DailyMetric record:")
        print(f"  ID: {test_metric.id}")
        print(f"  Date: {test_metric.metric_date}")
        print(f"  Total Creators: {test_metric.total_creators}")
        print(f"  Total Products Substituted: {test_metric.total_products_substituted}")
        print(f"  Total Products in System: {test_metric.total_products_in_system}")
        print(f"  Avg Products Per Creator: {test_metric.avg_products_per_creator}")
        print(f"  GMV: {test_metric.gmv_formatted}")
        print(f"  Status: {test_metric.collection_status}")
        
        return test_metric
        
    except Exception as e:
        print(f"❌ Failed to create test DailyMetric: {e}")
        import traceback
        print(traceback.format_exc())
        return None

def check_admin_url():
    """Check what the admin URL should be."""
    try:
        from tiktok.models import DailyMetric
        
        app_label = DailyMetric._meta.app_label
        model_name = DailyMetric._meta.model_name
        
        admin_url = f"/admin/{app_label}/{model_name}/"
        
        print(f"📋 Django Admin URL for DailyMetric:")
        print(f"  {admin_url}")
        print(f"  Full URL: http://localhost:8000{admin_url}")
        
        return admin_url
        
    except Exception as e:
        print(f"❌ Failed to get admin URL: {e}")
        return None

def main():
    """Run the test."""
    print("🧪 Create Test DailyMetric Record")
    print("=" * 40)
    
    # Create test record
    metric = create_test_metric()
    
    if metric:
        print("\n📋 Admin Information:")
        admin_url = check_admin_url()
        
        print(f"\n🎉 Success! You should now be able to see the DailyMetric")
        print(f"   in Django Admin at: {admin_url}")
        print(f"\n📋 Steps to view:")
        print(f"  1. Go to Django Admin: http://localhost:8000/admin/")
        print(f"  2. Look for 'TIKTOK' section")
        print(f"  3. Click on 'Daily Metrics'")
        print(f"  4. You should see the test record with ID {metric.id}")
        
        return True
    else:
        print("\n❌ Failed to create test record.")
        print("   The DailyMetric model may not be working correctly.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
