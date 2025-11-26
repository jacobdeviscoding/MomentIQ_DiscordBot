"""
Django management command to view Discord DM results after running cron jobs
Usage: python manage.py view_dm_results [--hours-back 24] [--detailed]
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from services.creator_dm_service import CreatorDMService
from services.discord_notifications import DiscordNotificationService
from tiktok.models import ShowcaseUpdate, NewSampleApplication, TTCreator
import json
import os


class Command(BaseCommand):
    help = 'View Discord DM results after running cron jobs'

    def add_arguments(self, parser):
        parser.add_argument(
            '--hours-back',
            type=int,
            default=24,
            help='Number of hours to look back for DM activity (default: 24)'
        )
        parser.add_argument(
            '--detailed',
            action='store_true',
            help='Show detailed per-creator breakdown'
        )
        parser.add_argument(
            '--test-run',
            action='store_true',
            help='Run a test to generate sample DM results'
        )

    def handle(self, *args, **options):
        hours_back = options['hours_back']
        detailed = options['detailed']
        test_run = options['test_run']
        
        self.stdout.write(
            self.style.SUCCESS(f"📊 Discord DM Results Viewer")
        )
        self.stdout.write("=" * 60)
        
        # Calculate time range
        now = timezone.now()
        cutoff_time = now - timedelta(hours=hours_back)
        
        self.stdout.write(f"📅 Viewing results for: Last {hours_back} hours")
        self.stdout.write(f"🕐 From: {cutoff_time.strftime('%Y-%m-%d %H:%M:%S')}")
        self.stdout.write(f"🕐 To: {now.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Initialize services
        creator_dm_service = CreatorDMService()
        discord_service = DiscordNotificationService()
        
        if test_run:
            self.stdout.write("\n🧪 Running Test DM Generation...")
            self.stdout.write("-" * 40)
            
            # Test showcase updates DMs
            showcase_results = creator_dm_service.send_daily_showcase_updates_to_creators(hours_back=hours_back)
            self.stdout.write(f"📤 Showcase Update DMs:")
            self.stdout.write(f"   ✅ Sent: {showcase_results['dms_sent']}")
            self.stdout.write(f"   ⏳ Queued: {showcase_results['dms_queued']}")
            self.stdout.write(f"   ❌ Failed: {showcase_results['dms_failed']}")
            
            # Test sample applications DMs
            sample_results = creator_dm_service.send_new_sample_applications_to_creators(hours_back=hours_back)
            self.stdout.write(f"\n📋 Sample Application DMs:")
            self.stdout.write(f"   ✅ Sent: {sample_results['dms_sent']}")
            self.stdout.write(f"   ⏳ Queued: {sample_results['dms_queued']}")
            self.stdout.write(f"   ❌ Failed: {sample_results['dms_failed']}")
        
        # 1. Show Discord Service Statistics
        self.stdout.write(f"\n1️⃣ Discord Service Statistics")
        self.stdout.write("-" * 40)
        
        try:
            stats = discord_service.get_detailed_stats()
            self.stdout.write(f"📊 Overall Stats:")
            self.stdout.write(f"   📤 Total attempts: {stats['stats'].get('total_attempts', 0)}")
            self.stdout.write(f"   ✅ Successful sends: {stats['stats'].get('successful_sends', 0)}")
            self.stdout.write(f"   ⏳ Queued messages: {stats['stats'].get('queued_messages', 0)}")
            self.stdout.write(f"   🚫 Rate limit hits: {stats['stats'].get('rate_limit_hits', 0)}")
            self.stdout.write(f"   ❌ Failed sends: {stats['stats'].get('failed_sends', 0)}")
            self.stdout.write(f"   📋 Current queue size: {stats['current_queue_size']}")
            
            # Show rate limiting status
            if stats['current_queue_size'] > 0:
                self.stdout.write(self.style.WARNING(f"⚠️ {stats['current_queue_size']} messages still in queue"))
            else:
                self.stdout.write(self.style.SUCCESS("✅ No messages in queue"))
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Error getting Discord stats: {e}"))
        
        # 2. Show Recent Showcase Updates Activity
        self.stdout.write(f"\n2️⃣ Recent Showcase Updates (Last {hours_back}h)")
        self.stdout.write("-" * 40)
        
        # Use the same filtering as the DM service
        showcase_updates = ShowcaseUpdate.objects.filter(
            replacement_completed_at__gte=cutoff_time,
            replacement_status='COMPLETED',
            remove_api_success=True,
            add_api_success=True
        ).select_related('affiliate_link_record')
        
        self.stdout.write(f"📊 Total successful updates: {showcase_updates.count()}")
        
        if showcase_updates.exists():
            # Group by creator
            creators_with_updates = {}
            for update in showcase_updates:
                if update.creator not in creators_with_updates:
                    creators_with_updates[update.creator] = []
                creators_with_updates[update.creator].append(update)
            
            self.stdout.write(f"👥 Creators with updates: {len(creators_with_updates)}")
            
            if detailed:
                self.stdout.write(f"\n📋 Detailed Breakdown:")
                for creator, updates in list(creators_with_updates.items())[:20]:
                    total_commission = sum(float(u.commission_improvement or 0) for u in updates)
                    self.stdout.write(f"   • {creator}: {len(updates)} updates, +{total_commission:.2f}% commission")
                
                if len(creators_with_updates) > 20:
                    self.stdout.write(f"   ... and {len(creators_with_updates) - 20} more creators")
        else:
            self.stdout.write("📭 No successful showcase updates found")
        
        # 3. Show Recent Sample Applications Activity
        self.stdout.write(f"\n3️⃣ Recent Sample Applications (Last {hours_back}h)")
        self.stdout.write("-" * 40)
        
        sample_apps = NewSampleApplication.objects.filter(
            created_at__gte=cutoff_time
        )
        
        self.stdout.write(f"📊 Total new applications: {sample_apps.count()}")
        
        if sample_apps.exists():
            # Group by creator
            creators_with_apps = {}
            for app in sample_apps:
                if app.creator not in creators_with_apps:
                    creators_with_apps[app.creator] = []
                creators_with_apps[app.creator].append(app)
            
            self.stdout.write(f"👥 Creators with new applications: {len(creators_with_apps)}")
            
            if detailed:
                self.stdout.write(f"\n📋 Detailed Breakdown:")
                for creator, apps in list(creators_with_apps.items())[:20]:
                    self.stdout.write(f"   • {creator}: {len(apps)} new application{'s' if len(apps) != 1 else ''}")
                
                if len(creators_with_apps) > 20:
                    self.stdout.write(f"   ... and {len(creators_with_apps) - 20} more creators")
        else:
            self.stdout.write("📭 No new sample applications found")
        
        # 4. Check Log Files
        self.stdout.write(f"\n4️⃣ Log File Analysis")
        self.stdout.write("-" * 40)
        
        log_files = [
            'logs/discord_dm.log',
            'logs/app.log',
            'logs/django.log'
        ]
        
        for log_file in log_files:
            if os.path.exists(log_file):
                self.stdout.write(f"📄 {log_file}: ✅ Exists")
                try:
                    with open(log_file, 'r') as f:
                        lines = f.readlines()
                        recent_lines = [line for line in lines[-100:] if 'DM' in line or 'discord' in line.lower()]
                        self.stdout.write(f"   📊 Recent DM-related entries: {len(recent_lines)}")
                except Exception as e:
                    self.stdout.write(f"   ❌ Error reading file: {e}")
            else:
                self.stdout.write(f"📄 {log_file}: ❌ Not found")
        
        # 5. Summary and Next Steps
        self.stdout.write("\n" + "=" * 60)
        self.stdout.write(self.style.SUCCESS("📋 Summary & Next Steps"))
        
        self.stdout.write(f"\n🎯 To check DM results after cron jobs:")
        self.stdout.write(f"1. Run this command: python manage.py view_dm_results --hours-back 24")
        self.stdout.write(f"2. Check detailed breakdown: python manage.py view_dm_results --detailed")
        self.stdout.write(f"3. Test DM functionality: python manage.py test_cron_dms --hours-back 24")
        self.stdout.write(f"4. View Discord service stats in real-time")
        self.stdout.write(f"5. Check log files for detailed DM activity")
        
        if not test_run:
            self.stdout.write(f"\n💡 Run with --test-run to actually send test DMs")
        
        self.stdout.write(f"\n✅ DM Results Review Completed!")
