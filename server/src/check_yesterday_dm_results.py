#!/usr/bin/env python
"""
Check yesterday's Discord DM results from cron jobs
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from django.utils import timezone
from tiktok.models import ShowcaseUpdate, NewSampleApplication
from services.creator_dm_service import CreatorDMService
from services.discord_notifications import DiscordNotificationService

def check_yesterday_results():
    """Check Discord DM results from yesterday's cron jobs"""
    
    print("📊 Yesterday's Discord DM Results")
    print("=" * 50)
    
    # Calculate yesterday's time range
    now = timezone.now()
    yesterday_start = now - timedelta(hours=24)
    
    print(f"📅 Checking period: {yesterday_start.strftime('%Y-%m-%d %H:%M')} to {now.strftime('%Y-%m-%d %H:%M')}")
    print()
    
    # 1. Check Showcase Updates that would trigger DMs
    print("1️⃣ Showcase Updates (DM Triggers)")
    print("-" * 40)
    
    # Use the same filtering as the DM service
    showcase_updates = ShowcaseUpdate.objects.filter(
        replacement_completed_at__gte=yesterday_start,
        replacement_status='COMPLETED',
        remove_api_success=True,
        add_api_success=True
    ).select_related('affiliate_link_record')
    
    print(f"📊 Total successful updates: {showcase_updates.count()}")
    
    if showcase_updates.exists():
        # Group by creator
        creators_with_updates = {}
        total_commission_improvement = 0
        
        for update in showcase_updates:
            if update.creator not in creators_with_updates:
                creators_with_updates[update.creator] = {
                    'count': 0,
                    'commission_improvement': 0,
                    'discord_id': update.discord_id
                }
            
            creators_with_updates[update.creator]['count'] += 1
            if update.commission_improvement:
                creators_with_updates[update.creator]['commission_improvement'] += float(update.commission_improvement)
                total_commission_improvement += float(update.commission_improvement)
        
        print(f"👥 Creators who should have received DMs: {len(creators_with_updates)}")
        print(f"💰 Total commission improvement: +{total_commission_improvement:.2f}%")
        
        print(f"\n📋 Top 10 Creators by Updates:")
        sorted_creators = sorted(creators_with_updates.items(), key=lambda x: x[1]['count'], reverse=True)
        
        for i, (creator, data) in enumerate(sorted_creators[:10], 1):
            print(f"   {i:2d}. {creator}: {data['count']} updates, +{data['commission_improvement']:.2f}% commission")
        
        if len(sorted_creators) > 10:
            print(f"   ... and {len(sorted_creators) - 10} more creators")
    else:
        print("📭 No successful showcase updates found")
    
    print()
    
    # 2. Check Sample Applications that would trigger DMs
    print("2️⃣ Sample Applications (DM Triggers)")
    print("-" * 40)
    
    sample_apps = NewSampleApplication.objects.filter(
        created_at__gte=yesterday_start
    )
    
    print(f"📊 Total new sample applications: {sample_apps.count()}")
    
    if sample_apps.exists():
        # Group by creator
        creators_with_apps = {}
        
        for app in sample_apps:
            if app.creator not in creators_with_apps:
                creators_with_apps[app.creator] = {
                    'count': 0,
                    'discord_id': app.discord_id
                }
            creators_with_apps[app.creator]['count'] += 1
        
        print(f"👥 Creators who should have received sample app DMs: {len(creators_with_apps)}")
        
        print(f"\n📋 Top 10 Creators by Sample Apps:")
        sorted_creators = sorted(creators_with_apps.items(), key=lambda x: x[1]['count'], reverse=True)
        
        for i, (creator, data) in enumerate(sorted_creators[:10], 1):
            print(f"   {i:2d}. {creator}: {data['count']} new applications")
        
        if len(sorted_creators) > 10:
            print(f"   ... and {len(sorted_creators) - 10} more creators")
    else:
        print("📭 No new sample applications found")
    
    print()
    
    # 3. Check Discord Service Stats
    print("3️⃣ Discord Service Statistics")
    print("-" * 40)
    
    try:
        discord_service = DiscordNotificationService()
        stats = discord_service.get_detailed_stats()
        
        print(f"📊 Current Discord Service Stats:")
        print(f"   📤 Total attempts: {stats['stats'].get('total_attempts', 0)}")
        print(f"   ✅ Successful sends: {stats['stats'].get('successful_sends', 0)}")
        print(f"   ⏳ Queued messages: {stats['stats'].get('queued_messages', 0)}")
        print(f"   🚫 Rate limit hits: {stats['stats'].get('rate_limit_hits', 0)}")
        print(f"   ❌ Failed sends: {stats['stats'].get('failed_sends', 0)}")
        print(f"   📋 Current queue size: {stats['current_queue_size']}")
        
        if stats['current_queue_size'] > 0:
            print(f"   ⚠️ {stats['current_queue_size']} messages still in queue")
        else:
            print(f"   ✅ No messages in queue")
            
    except Exception as e:
        print(f"❌ Error getting Discord stats: {e}")
    
    print()
    
    # 4. Test DM Functionality (dry run)
    print("4️⃣ Testing DM Functionality (Dry Run)")
    print("-" * 40)
    
    try:
        creator_dm_service = CreatorDMService()
        
        # Test showcase updates DMs
        print("📤 Testing Showcase Update DMs...")
        showcase_results = creator_dm_service.send_daily_showcase_updates_to_creators(hours_back=24)
        
        print(f"   📊 Results:")
        print(f"   ✅ DMs sent: {showcase_results.get('dms_sent', 0)}")
        print(f"   ⏳ DMs queued: {showcase_results.get('dms_queued', 0)}")
        print(f"   ❌ DMs failed: {showcase_results.get('dms_failed', 0)}")
        print(f"   👥 Creators messaged: {showcase_results.get('creators_messaged', 0)}")
        print(f"   📋 Total updates processed: {showcase_results.get('total_updates', 0)}")
        
        # Show any errors
        if 'creator_details' in showcase_results:
            failed_creators = [c for c in showcase_results['creator_details'] if c.get('status') == 'failed']
            if failed_creators:
                print(f"\n   ❌ Failed DMs:")
                for creator in failed_creators[:5]:
                    print(f"      • {creator.get('creator', 'Unknown')}: {creator.get('error', 'Unknown error')}")
        
        print()
        
        # Test sample applications DMs
        print("📋 Testing Sample Application DMs...")
        sample_results = creator_dm_service.send_new_sample_applications_to_creators(hours_back=24)
        
        print(f"   📊 Results:")
        print(f"   ✅ DMs sent: {sample_results.get('dms_sent', 0)}")
        print(f"   ⏳ DMs queued: {sample_results.get('dms_queued', 0)}")
        print(f"   ❌ DMs failed: {sample_results.get('dms_failed', 0)}")
        print(f"   👥 Creators messaged: {sample_results.get('creators_messaged', 0)}")
        print(f"   📋 Total applications processed: {sample_results.get('total_applications', 0)}")
        
    except Exception as e:
        print(f"❌ Error testing DM functionality: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    print("=" * 50)
    print("✅ Yesterday's DM Results Check Complete!")
    
    print(f"\n💡 Summary:")
    if showcase_updates.exists() or sample_apps.exists():
        print(f"   • There WAS activity that should have triggered DMs")
        print(f"   • Check if DMs were actually sent to creators")
        print(f"   • Verify Discord bot is working properly")
    else:
        print(f"   • No activity found that would trigger DMs")
        print(f"   • This is normal if no showcase updates or sample apps occurred")
    
    print(f"\n🔧 Next Steps:")
    print(f"   1. Check Discord channels/DMs to verify delivery")
    print(f"   2. Run: python manage.py test_discord_notifications")
    print(f"   3. Check Discord bot logs for any errors")
    print(f"   4. Verify Discord bot permissions and token")

if __name__ == "__main__":
    check_yesterday_results()
