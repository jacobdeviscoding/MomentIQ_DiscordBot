#!/usr/bin/env python3
"""
Test script to verify async campaign products sync functionality.
This script tests the Celery task directly without going through the API.
"""

import os
import sys
import django
from pathlib import Path

# Add the server/src directory to Python path
server_src = Path(__file__).parent
sys.path.insert(0, str(server_src))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

def test_celery_connection():
    """Test if Celery can connect to Redis broker."""
    print("🔍 Testing Celery connection...")
    
    try:
        from config.celery import app as celery_app
        
        # Test broker connection
        inspect = celery_app.control.inspect()
        stats = inspect.stats()
        
        if stats:
            print("✅ Celery broker connection successful")
            print(f"📊 Active workers: {len(stats)}")
            for worker_name, worker_stats in stats.items():
                print(f"  - {worker_name}: {worker_stats.get('pool', {}).get('max-concurrency', 'unknown')} max concurrency")
            return True
        else:
            print("❌ No Celery workers found")
            return False
            
    except Exception as e:
        print(f"❌ Celery connection failed: {e}")
        return False

def test_redis_connection():
    """Test if Redis is accessible."""
    print("\n🔍 Testing Redis connection...")
    
    try:
        import redis
        from django.conf import settings
        
        # Get Redis URL from Celery settings
        broker_url = settings.CELERY_BROKER_URL
        print(f"📡 Broker URL: {broker_url}")
        
        # Create Redis client
        r = redis.from_url(broker_url)
        
        # Test connection
        r.ping()
        print("✅ Redis connection successful")
        
        # Get some info
        info = r.info()
        print(f"📊 Redis version: {info.get('redis_version', 'unknown')}")
        print(f"📊 Connected clients: {info.get('connected_clients', 'unknown')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Redis connection failed: {e}")
        return False

def test_async_task():
    """Test the async campaign products sync task."""
    print("\n🔍 Testing async campaign products sync task...")
    
    try:
        from tiktok.tasks import sync_campaign_products_async
        
        print("📋 Task imported successfully")
        
        # Check if we have campaigns to sync
        from tiktok.models import Campaign
        campaign_count = Campaign.objects.count()
        print(f"📊 Found {campaign_count} campaigns in database")
        
        if campaign_count == 0:
            print("⚠️ No campaigns found - task will complete quickly")
        
        # Start the async task
        print("🚀 Starting async task...")
        task = sync_campaign_products_async.delay()
        
        print(f"✅ Task started with ID: {task.id}")
        print(f"📊 Task status: {task.status}")
        
        # Wait a bit and check status
        import time
        time.sleep(2)
        
        print(f"📊 Task status after 2s: {task.status}")
        
        if task.ready():
            print("✅ Task completed quickly")
            result = task.result
            print(f"📊 Result: {result}")
        else:
            print("⏳ Task is still running - this is expected for large datasets")
            print(f"💡 Use this task ID to check status: {task.id}")
        
        return True
        
    except Exception as e:
        print(f"❌ Async task test failed: {e}")
        import traceback
        print(f"🔍 Full traceback: {traceback.format_exc()}")
        return False

def main():
    """Run all tests."""
    print("🧪 Testing Async Campaign Products Sync")
    print("=" * 50)
    
    # Test Redis connection
    redis_ok = test_redis_connection()
    
    # Test Celery connection
    celery_ok = test_celery_connection()
    
    # Test async task (only if Redis and Celery are working)
    if redis_ok and celery_ok:
        task_ok = test_async_task()
    else:
        print("\n⚠️ Skipping async task test due to connection issues")
        task_ok = False
    
    # Summary
    print("\n" + "=" * 50)
    print("🏁 Test Summary:")
    print(f"  Redis Connection: {'✅' if redis_ok else '❌'}")
    print(f"  Celery Connection: {'✅' if celery_ok else '❌'}")
    print(f"  Async Task: {'✅' if task_ok else '❌'}")
    
    if redis_ok and celery_ok and task_ok:
        print("\n🎉 All tests passed! Async sync should work via API.")
    else:
        print("\n🚨 Some tests failed. Check the issues above.")
        
        if not redis_ok:
            print("💡 Redis issue: Make sure Redis container is running")
        if not celery_ok:
            print("💡 Celery issue: Make sure Celery worker container is running")
        if not task_ok:
            print("💡 Task issue: Check the error details above")

if __name__ == "__main__":
    main()
