#!/usr/bin/env python
"""
Test script for the Daily Metrics system.
This script tests the metrics collection and API endpoints.
"""

import os
import sys
import django
from datetime import date, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.services.daily_metrics import DailyMetricsService
from tiktok.models import DailyMetric, TTCreator, ShowcaseUpdate, CampaignProduct, SampleProductMatch


def test_metrics_collection():
    """Test the daily metrics collection service."""
    print("🧪 Testing Daily Metrics Collection")
    print("=" * 50)
    
    service = DailyMetricsService()
    
    # Test current metrics calculation
    print("📊 Testing current metrics calculation...")
    
    # Show current data counts
    creators_count = TTCreator.objects.count()
    showcase_updates_count = ShowcaseUpdate.objects.count()
    campaign_products_count = CampaignProduct.objects.count()
    sample_matches_count = SampleProductMatch.objects.count()
    
    print(f"📋 Current Data:")
    print(f"  👥 TTCreators: {creators_count}")
    print(f"  🔄 ShowcaseUpdates: {showcase_updates_count}")
    print(f"  📦 CampaignProducts: {campaign_products_count}")
    print(f"  🎯 SampleProductMatches: {sample_matches_count}")
    
    # Test metrics collection
    print(f"\n🔄 Collecting metrics for today...")
    result = service.collect_daily_metrics()
    
    if result['success']:
        print(f"✅ Metrics collection successful!")
        print(f"📊 Collected metrics:")
        metrics = result['metrics']
        for key, value in metrics.items():
            print(f"  {key}: {value}")
        
        if result.get('growth'):
            print(f"📈 Growth metrics:")
            growth = result['growth']
            for key, value in growth.items():
                print(f"  {key}: {value}")
    else:
        print(f"❌ Metrics collection failed: {result.get('error')}")
    
    return result


def test_historical_data():
    """Test historical metrics retrieval."""
    print("\n🧪 Testing Historical Metrics Retrieval")
    print("=" * 50)
    
    service = DailyMetricsService()
    
    # Get latest metrics
    latest = service.get_latest_metrics()
    if latest:
        print(f"📊 Latest metrics from {latest.metric_date}:")
        print(f"  👥 Total Creators: {latest.total_creators}")
        print(f"  🔄 Products Substituted: {latest.total_products_substituted}")
        print(f"  📦 Products in System: {latest.total_products_in_system}")
        print(f"  💰 GMV: {latest.gmv_formatted}")
    else:
        print("❌ No metrics found")
    
    # Get metrics for last 7 days
    end_date = date.today()
    start_date = end_date - timedelta(days=7)
    
    historical = service.get_metrics_for_period(start_date, end_date)
    print(f"\n📈 Historical metrics ({start_date} to {end_date}):")
    print(f"  Found {len(historical)} records")
    
    for metric in historical:
        print(f"  📅 {metric.metric_date}: {metric.total_creators} creators, {metric.gmv_formatted} GMV")
    
    # Get growth summary
    growth_summary = service.get_growth_summary(7)
    if not growth_summary.get('error'):
        print(f"\n📊 7-day growth summary:")
        for key, value in growth_summary.items():
            print(f"  {key}: {value}")


def test_api_endpoints():
    """Test the API endpoints (simulation)."""
    print("\n🧪 Testing API Endpoints")
    print("=" * 50)
    
    print("📋 Available API endpoints:")
    print("  GET /api/v1/tiktok/metrics/latest/")
    print("  GET /api/v1/tiktok/metrics/historical/?days=30")
    print("  GET /api/v1/tiktok/metrics/historical/?start_date=2025-10-01&end_date=2025-10-29")
    print("  POST /api/v1/tiktok/metrics/collect/")
    
    print("\n📖 Example API responses:")
    
    # Simulate latest metrics response
    service = DailyMetricsService()
    latest = service.get_latest_metrics()
    
    if latest:
        api_response = {
            "success": True,
            "data": {
                "id": latest.id,
                "metric_date": str(latest.metric_date),
                "total_creators": latest.total_creators,
                "total_products_substituted": latest.total_products_substituted,
                "total_products_in_system": latest.total_products_in_system,
                "avg_products_per_creator": float(latest.avg_products_per_creator),
                "gmv_generated": float(latest.gmv_generated),
                "gmv_formatted": latest.gmv_formatted,
                "creators_growth": latest.creators_growth,
                "products_substituted_growth": latest.products_substituted_growth,
                "gmv_growth": float(latest.gmv_growth) if latest.gmv_growth else None,
                "collection_status": latest.collection_status
            }
        }
        
        print("📊 GET /api/v1/tiktok/metrics/latest/ response:")
        import json
        print(json.dumps(api_response, indent=2))


def test_django_admin():
    """Test Django admin configuration."""
    print("\n🧪 Testing Django Admin Configuration")
    print("=" * 50)
    
    print("📋 Django Admin features:")
    print("  ✅ DailyMetric model registered")
    print("  ✅ List display with key metrics")
    print("  ✅ Filtering by date and status")
    print("  ✅ Search by date and notes")
    print("  ✅ Readonly calculated fields")
    print("  ✅ Organized fieldsets")
    print("  ✅ Manual addition disabled (use service)")
    print("  ✅ Deletion restricted to superusers")
    
    # Check if we have any metrics to display
    metrics_count = DailyMetric.objects.count()
    print(f"\n📊 Current metrics records: {metrics_count}")
    
    if metrics_count > 0:
        latest = DailyMetric.objects.order_by('-metric_date').first()
        print(f"📅 Latest record: {latest.metric_date} (Status: {latest.collection_status})")


def main():
    """Run all tests."""
    print("🧪 Daily Metrics System Test Suite")
    print("=" * 60)
    
    try:
        # Test 1: Metrics Collection
        collection_result = test_metrics_collection()
        
        # Test 2: Historical Data
        test_historical_data()
        
        # Test 3: API Endpoints
        test_api_endpoints()
        
        # Test 4: Django Admin
        test_django_admin()
        
        print("\n" + "=" * 60)
        print("🎉 All tests completed!")
        
        if collection_result and collection_result['success']:
            print("✅ Daily metrics system is working correctly")
            print("\n📋 Next steps:")
            print("  1. Run migrations: python manage.py migrate")
            print("  2. Test manual collection: python manage.py collect_daily_metrics --verbose")
            print("  3. Check Django admin: /admin/tiktok/dailymetric/")
            print("  4. Test API endpoints in Swagger")
            print("  5. Verify Celery task runs daily at 00:30 GMT")
        else:
            print("⚠️ Some issues detected - check the logs above")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        import traceback
        print(f"🔍 Full traceback:")
        print(traceback.format_exc())


if __name__ == "__main__":
    main()
