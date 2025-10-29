#!/usr/bin/env python
"""
Simple test to verify the Daily Metrics system is working.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

def test_import():
    """Test if we can import the DailyMetric model."""
    try:
        from tiktok.models import DailyMetric
        print("✅ DailyMetric model imported successfully")
        return True
    except Exception as e:
        print(f"❌ Failed to import DailyMetric: {e}")
        return False

def test_service():
    """Test if we can import and use the DailyMetricsService."""
    try:
        from tiktok.services.daily_metrics import DailyMetricsService
        service = DailyMetricsService()
        print("✅ DailyMetricsService imported and instantiated successfully")
        return True
    except Exception as e:
        print(f"❌ Failed to import/use DailyMetricsService: {e}")
        return False

def test_basic_counts():
    """Test basic database counts."""
    try:
        from tiktok.models import TTCreator, ShowcaseUpdate, CampaignProduct, SampleProductMatch
        
        creators_count = TTCreator.objects.count()
        showcase_updates_count = ShowcaseUpdate.objects.count()
        campaign_products_count = CampaignProduct.objects.count()
        sample_matches_count = SampleProductMatch.objects.count()
        
        print(f"📊 Current Database Counts:")
        print(f"  👥 TTCreators: {creators_count}")
        print(f"  🔄 ShowcaseUpdates: {showcase_updates_count}")
        print(f"  📦 CampaignProducts: {campaign_products_count}")
        print(f"  🎯 SampleProductMatches: {sample_matches_count}")
        
        return True
    except Exception as e:
        print(f"❌ Failed to get database counts: {e}")
        return False

def test_metrics_collection():
    """Test metrics collection."""
    try:
        from tiktok.services.daily_metrics import DailyMetricsService
        
        service = DailyMetricsService()
        result = service.collect_daily_metrics()
        
        if result['success']:
            print("✅ Metrics collection successful!")
            print(f"📊 Collected metrics for {result['date']}:")
            metrics = result['metrics']
            for key, value in metrics.items():
                print(f"  {key}: {value}")
            return True
        else:
            print(f"❌ Metrics collection failed: {result.get('error')}")
            return False
            
    except Exception as e:
        print(f"❌ Failed to collect metrics: {e}")
        return False

def main():
    """Run all tests."""
    print("🧪 Simple Daily Metrics Test")
    print("=" * 40)
    
    tests = [
        ("Import Test", test_import),
        ("Service Test", test_service),
        ("Database Counts", test_basic_counts),
        ("Metrics Collection", test_metrics_collection),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n🔍 Running {test_name}...")
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} PASSED")
            else:
                print(f"❌ {test_name} FAILED")
        except Exception as e:
            print(f"❌ {test_name} FAILED with exception: {e}")
    
    print("\n" + "=" * 40)
    print(f"🎯 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Daily Metrics system is working.")
        print("\n📋 Next steps:")
        print("  1. Check Django admin: /admin/tiktok/dailymetric/")
        print("  2. Test API endpoints in Swagger")
        print("  3. Verify Celery task runs daily at 00:30 GMT")
    else:
        print("⚠️ Some tests failed. Check the errors above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
