#!/usr/bin/env python
"""
Django shell compatible test for Discord DM functionality
Run this in AWS EC2 Django shell: exec(open('test_cron_dms_shell.py').read())
"""

from datetime import datetime, timedelta
from django.utils import timezone
from services.creator_dm_service import CreatorDMService
from services.discord_notifications import DiscordNotificationService
from tiktok.models import ShowcaseUpdate, NewSampleApplication, TTCreator

print("🚀 Testing Discord DM Functionality - Django Shell Version")
print("=" * 60)

# Calculate yesterday's time range
now = timezone.now()
yesterday_start = now - timedelta(days=1)

print(f"📅 Testing period: Last 24 hours from {yesterday_start.strftime('%Y-%m-%d %H:%M')}")

# Initialize services
creator_dm_service = CreatorDMService()
discord_service = DiscordNotificationService()

# Test 1: Generate test Discord DM logs
print("\n1️⃣ Generating Test Discord DM Logs...")
print("-" * 40)

test_embed = {
    "title": "🧪 Test Discord DM - Cron Job Simulation",
    "description": "Testing Discord DM logging for yesterday's cron job results",
    "color": 0x00ff00,
    "fields": [
        {"name": "Test Type", "value": "Cron Job Simulation", "inline": True},
        {"name": "Status", "value": "✅ Success", "inline": True}
    ]
}

# Generate test logs
discord_service._log_dm_attempt(
    discord_id="1282720847378911234",
    embed=test_embed,
    action="SENT",
    details="Test DM for cron job simulation - sent successfully"
)

discord_service._log_dm_attempt(
    discord_id="9876543210987654321",
    embed=test_embed,
    action="QUEUED",
    details="Test DM for cron job simulation - queued due to rate limiting"
)

print("✅ Test Discord DM logs generated!")

# Test 2: Check yesterday's showcase updates
print("\n2️⃣ Checking Yesterday's Showcase Updates...")
print("-" * 40)

showcase_updates = ShowcaseUpdate.objects.filter(
    replacement_completed_at__gte=yesterday_start,
    replacement_status='COMPLETED'
)

print(f"📊 Found {showcase_updates.count()} showcase updates from yesterday")

if showcase_updates.exists():
    # Group by creator
    creators_with_updates = {}
    for update in showcase_updates:
        if update.creator not in creators_with_updates:
            creators_with_updates[update.creator] = []
        creators_with_updates[update.creator].append(update)
    
    print(f"👥 {len(creators_with_updates)} creators had showcase updates:")
    for creator, updates in list(creators_with_updates.items())[:5]:  # Show first 5
        print(f"   • {creator}: {len(updates)} update{'s' if len(updates) != 1 else ''}")
    
    if len(creators_with_updates) > 5:
        print(f"   ... and {len(creators_with_updates) - 5} more creators")

# Test 3: Check yesterday's sample applications
print("\n3️⃣ Checking Yesterday's Sample Applications...")
print("-" * 40)

sample_apps = NewSampleApplication.objects.filter(
    created_at__gte=yesterday_start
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
    for creator, apps in list(creators_with_apps.items())[:5]:  # Show first 5
        print(f"   • {creator}: {len(apps)} application{'s' if len(apps) != 1 else ''}")
    
    if len(creators_with_apps) > 5:
        print(f"   ... and {len(creators_with_apps) - 5} more creators")

# Test 4: Test sending DMs (if data exists)
print("\n4️⃣ Testing DM Sending...")
print("-" * 40)

if showcase_updates.exists():
    print("📤 Testing showcase update DMs...")
    try:
        dm_results = creator_dm_service.send_daily_showcase_updates_to_creators(hours_back=24)
        print(f"   ✅ DMs sent: {dm_results['dms_sent']}")
        print(f"   ⏳ DMs queued: {dm_results['dms_queued']}")
        print(f"   ❌ DMs failed: {dm_results['dms_failed']}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

if sample_apps.exists():
    print("📤 Testing sample application DMs...")
    try:
        sample_results = creator_dm_service.send_new_sample_applications_to_creators(hours_back=24)
        print(f"   ✅ DMs sent: {sample_results['dms_sent']}")
        print(f"   ⏳ DMs queued: {sample_results['dms_queued']}")
        print(f"   ❌ DMs failed: {sample_results['dms_failed']}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

# Test 5: Discord service statistics
print("\n5️⃣ Discord Service Statistics...")
print("-" * 40)

stats = discord_service.get_detailed_stats()
print(f"📊 Discord DM Stats:")
print(f"   📤 Total attempts: {stats['stats'].get('total_attempts', 0)}")
print(f"   ✅ Successful sends: {stats['stats'].get('successful_sends', 0)}")
print(f"   ⏳ Queued messages: {stats['stats'].get('queued_messages', 0)}")
print(f"   🚫 Rate limit hits: {stats['stats'].get('rate_limit_hits', 0)}")
print(f"   ❌ Failed sends: {stats['stats'].get('failed_sends', 0)}")
print(f"   📋 Current queue size: {stats['current_queue_size']}")

print("\n" + "=" * 60)
print("✅ Discord DM Test Completed!")
print("\n📋 Next Steps:")
print("1. Check Discord DM logs: python manage.py discord_logs_simple")
print("2. Check logs/discord_dm.log file")
print("3. Run actual cron job: python manage.py update_creator_metrics --summary")
