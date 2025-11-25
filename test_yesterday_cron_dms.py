#!/usr/bin/env python
"""
Test script for Discord DM functionality using yesterday's cron job results
Run this in AWS EC2 to test the complete Discord DM workflow
"""

import os
import sys
import django
from pathlib import Path
from datetime import datetime, timedelta

# Add the server/src directory to Python path
server_src_path = Path(__file__).parent / "server" / "src"
sys.path.insert(0, str(server_src_path))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from django.utils import timezone
from services.creator_dm_service import CreatorDMService
from services.discord_notifications import DiscordNotificationService
from tiktok.models import ShowcaseUpdate, NewSampleApplication, TTCreator

def test_yesterday_cron_results():
    """Test Discord DM functionality with yesterday's cron job results"""
    
    print("🚀 Testing Discord DM Functionality with Yesterday's Cron Results")
    print("=" * 70)
    
    # Calculate yesterday's time range
    now = timezone.now()
    yesterday_start = now - timedelta(days=1)
    yesterday_end = now
    
    print(f"📅 Testing period: {yesterday_start.strftime('%Y-%m-%d %H:%M')} to {yesterday_end.strftime('%Y-%m-%d %H:%M')}")
    
    # Initialize services
    creator_dm_service = CreatorDMService()
    discord_service = DiscordNotificationService()
    
    # Test 1: Check yesterday's showcase updates
    print("\n1️⃣ Testing Showcase Updates DMs...")
    print("-" * 50)
    
    showcase_updates = ShowcaseUpdate.objects.filter(
        replacement_completed_at__gte=yesterday_start,
        replacement_completed_at__lt=yesterday_end,
        replacement_status='COMPLETED'
    ).select_related('affiliate_link_record')
    
    print(f"📊 Found {showcase_updates.count()} showcase updates from yesterday")
    
    if showcase_updates.exists():
        # Group by creator
        creators_with_updates = {}
        for update in showcase_updates:
            if update.creator not in creators_with_updates:
                creators_with_updates[update.creator] = []
            creators_with_updates[update.creator].append(update)
        
        print(f"👥 {len(creators_with_updates)} creators had showcase updates:")
        for creator, updates in creators_with_updates.items():
            print(f"   • {creator}: {len(updates)} update{'s' if len(updates) != 1 else ''}")
        
        # Send DMs for showcase updates
        dm_results = creator_dm_service.send_daily_showcase_updates_to_creators(hours_back=24)
        print(f"\n📤 Showcase Update DM Results:")
        print(f"   👥 Creators messaged: {dm_results['creators_messaged']}")
        print(f"   📦 Total updates: {dm_results['total_updates']}")
        print(f"   ✅ DMs sent: {dm_results['dms_sent']}")
        print(f"   ⏳ DMs queued: {dm_results['dms_queued']}")
        print(f"   ❌ DMs failed: {dm_results['dms_failed']}")
    else:
        print("📭 No showcase updates found from yesterday")
    
    # Test 2: Check yesterday's sample applications
    print("\n2️⃣ Testing Sample Applications DMs...")
    print("-" * 50)
    
    sample_apps = NewSampleApplication.objects.filter(
        created_at__gte=yesterday_start,
        created_at__lt=yesterday_end
    )
    
    print(f"📊 Found {sample_apps.count()} new sample applications from yesterday")
    
    if sample_apps.exists():
        # Group by creator
        creators_with_apps = {}
        for app in sample_apps:
            if app.creator not in creators_with_apps:
                creators_with_apps[app.creator] = []
            creators_with_apps[app.creator].append(app)
        
        print(f"👥 {len(creators_with_apps)} creators had new sample applications:")
        for creator, apps in creators_with_apps.items():
            print(f"   • {creator}: {len(apps)} application{'s' if len(apps) != 1 else ''}")
        
        # Send DMs for sample applications
        sample_results = creator_dm_service.send_new_sample_applications_to_creators(hours_back=24)
        print(f"\n📤 Sample Applications DM Results:")
        print(f"   👥 Creators messaged: {sample_results['creators_messaged']}")
        print(f"   📦 Total applications: {sample_results['total_applications']}")
        print(f"   ✅ DMs sent: {sample_results['dms_sent']}")
        print(f"   ⏳ DMs queued: {sample_results['dms_queued']}")
        print(f"   ❌ DMs failed: {sample_results['dms_failed']}")
    else:
        print("📭 No new sample applications found from yesterday")
    
    # Test 3: Test creator metrics update notification
    print("\n3️⃣ Testing Creator Metrics Update...")
    print("-" * 50)
    
    # Simulate metrics update results
    mock_results = {
        'creators_updated': len(TTCreator.objects.filter(is_active=True)),
        'total_products_substituted': showcase_updates.count(),
        'total_gmv_generated': sum(float(update.gmv_generated or 0) for update in showcase_updates),
        'errors': []
    }
    
    print(f"📊 Mock Metrics Results:")
    print(f"   👥 Creators updated: {mock_results['creators_updated']}")
    print(f"   📦 Products substituted: {mock_results['total_products_substituted']}")
    print(f"   💰 GMV generated: ${mock_results['total_gmv_generated']:.2f}")
    
    # Test the notification function
    try:
        from worker.update_creator_metrics import send_metrics_update_notification
        send_metrics_update_notification(mock_results)
        print("✅ Metrics update notification sent successfully")
    except Exception as e:
        print(f"❌ Error sending metrics notification: {e}")
    
    # Test 4: Check Discord service statistics
    print("\n4️⃣ Discord Service Statistics...")
    print("-" * 50)
    
    stats = discord_service.get_detailed_stats()
    print(f"📊 Discord DM Stats:")
    print(f"   📤 Total attempts: {stats['stats'].get('total_attempts', 0)}")
    print(f"   ✅ Successful sends: {stats['stats'].get('successful_sends', 0)}")
    print(f"   ⏳ Queued messages: {stats['stats'].get('queued_messages', 0)}")
    print(f"   🚫 Rate limit hits: {stats['stats'].get('rate_limit_hits', 0)}")
    print(f"   ❌ Failed sends: {stats['stats'].get('failed_sends', 0)}")
    print(f"   📋 Current queue size: {stats['current_queue_size']}")
    
    print("\n" + "=" * 70)
    print("✅ Yesterday's Cron Job DM Test Completed!")
    print("\n📋 Next Steps:")
    print("1. Check Discord DM logs:")
    print("   python manage.py discord_logs_simple")
    print("2. Check the logs/discord_dm.log file")
    print("3. Verify DMs were received in Discord")
    print("4. Run actual cron jobs:")
    print("   python manage.py update_creator_metrics --summary")

if __name__ == "__main__":
    test_yesterday_cron_results()
