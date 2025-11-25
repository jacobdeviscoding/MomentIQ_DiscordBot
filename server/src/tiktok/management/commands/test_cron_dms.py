"""
Django management command to test Discord DM functionality for cron jobs
Usage: python manage.py test_cron_dms [--hours-back 24] [--dry-run]
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from services.creator_dm_service import CreatorDMService
from services.discord_notifications import DiscordNotificationService
from tiktok.models import ShowcaseUpdate, NewSampleApplication, TTCreator


class Command(BaseCommand):
    help = 'Test Discord DM functionality for cron job results'

    def add_arguments(self, parser):
        parser.add_argument(
            '--hours-back',
            type=int,
            default=24,
            help='Number of hours to look back for data (default: 24)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be sent without actually sending DMs'
        )
        parser.add_argument(
            '--generate-test-logs',
            action='store_true',
            help='Generate test Discord DM logs'
        )

    def handle(self, *args, **options):
        hours_back = options['hours_back']
        dry_run = options['dry_run']
        generate_test_logs = options['generate_test_logs']
        
        self.stdout.write(
            self.style.SUCCESS(f"🚀 Testing Discord DM Functionality for Cron Jobs")
        )
        self.stdout.write("=" * 70)
        
        # Calculate time range
        now = timezone.now()
        cutoff_time = now - timedelta(hours=hours_back)
        
        self.stdout.write(f"📅 Testing period: Last {hours_back} hours from {cutoff_time.strftime('%Y-%m-%d %H:%M')}")
        
        if dry_run:
            self.stdout.write(self.style.WARNING("🔍 DRY RUN MODE - No DMs will be sent"))
        
        # Initialize services
        creator_dm_service = CreatorDMService()
        discord_service = DiscordNotificationService()
        
        # Generate test logs if requested
        if generate_test_logs:
            self.stdout.write("\n1️⃣ Generating Test Discord DM Logs...")
            self.stdout.write("-" * 50)
            
            test_embed = {
                "title": "🧪 Test Discord DM - Cron Job Test",
                "description": f"Testing Discord DM logging for last {hours_back} hours",
                "color": 0x00ff00,
                "fields": [
                    {"name": "Test Type", "value": "Management Command Test", "inline": True},
                    {"name": "Hours Back", "value": str(hours_back), "inline": True},
                    {"name": "Status", "value": "✅ Success", "inline": True}
                ]
            }
            
            # Generate test logs
            discord_service._log_dm_attempt(
                discord_id="1282720847378911234",
                embed=test_embed,
                action="SENT",
                details=f"Test DM for cron job - {hours_back} hours back"
            )
            
            discord_service._log_dm_attempt(
                discord_id="9876543210987654321",
                embed=test_embed,
                action="QUEUED",
                details="Test DM queued due to rate limiting"
            )
            
            self.stdout.write(self.style.SUCCESS("✅ Test Discord DM logs generated!"))
        
        # Check showcase updates
        self.stdout.write(f"\n2️⃣ Checking Showcase Updates (Last {hours_back} hours)...")
        self.stdout.write("-" * 50)
        
        showcase_updates = ShowcaseUpdate.objects.filter(
            replacement_completed_at__gte=cutoff_time,
            replacement_status='COMPLETED'
        ).select_related('affiliate_link_record')
        
        self.stdout.write(f"📊 Found {showcase_updates.count()} showcase updates")
        
        if showcase_updates.exists():
            # Group by creator
            creators_with_updates = {}
            for update in showcase_updates:
                if update.creator not in creators_with_updates:
                    creators_with_updates[update.creator] = []
                creators_with_updates[update.creator].append(update)
            
            self.stdout.write(f"👥 {len(creators_with_updates)} creators had showcase updates:")
            for creator, updates in list(creators_with_updates.items())[:10]:
                self.stdout.write(f"   • {creator}: {len(updates)} update{'s' if len(updates) != 1 else ''}")
            
            if len(creators_with_updates) > 10:
                self.stdout.write(f"   ... and {len(creators_with_updates) - 10} more creators")
            
            # Send DMs for showcase updates
            if not dry_run:
                self.stdout.write("\n📤 Sending showcase update DMs...")
                dm_results = creator_dm_service.send_daily_showcase_updates_to_creators(hours_back=hours_back)
                self.stdout.write(f"   ✅ DMs sent: {dm_results['dms_sent']}")
                self.stdout.write(f"   ⏳ DMs queued: {dm_results['dms_queued']}")
                self.stdout.write(f"   ❌ DMs failed: {dm_results['dms_failed']}")
            else:
                self.stdout.write(f"   🔍 Would send DMs to {len(creators_with_updates)} creators")
        else:
            self.stdout.write("📭 No showcase updates found")
        
        # Check sample applications
        self.stdout.write(f"\n3️⃣ Checking Sample Applications (Last {hours_back} hours)...")
        self.stdout.write("-" * 50)
        
        sample_apps = NewSampleApplication.objects.filter(
            created_at__gte=cutoff_time
        )
        
        self.stdout.write(f"📊 Found {sample_apps.count()} new sample applications")
        
        if sample_apps.exists():
            # Group by creator
            creators_with_apps = {}
            for app in sample_apps:
                if app.creator not in creators_with_apps:
                    creators_with_apps[app.creator] = []
                creators_with_apps[app.creator].append(app)
            
            self.stdout.write(f"👥 {len(creators_with_apps)} creators had new sample applications:")
            for creator, apps in list(creators_with_apps.items())[:10]:
                self.stdout.write(f"   • {creator}: {len(apps)} application{'s' if len(apps) != 1 else ''}")
            
            if len(creators_with_apps) > 10:
                self.stdout.write(f"   ... and {len(creators_with_apps) - 10} more creators")
            
            # Send DMs for sample applications
            if not dry_run:
                self.stdout.write("\n📤 Sending sample application DMs...")
                sample_results = creator_dm_service.send_new_sample_applications_to_creators(hours_back=hours_back)
                self.stdout.write(f"   ✅ DMs sent: {sample_results['dms_sent']}")
                self.stdout.write(f"   ⏳ DMs queued: {sample_results['dms_queued']}")
                self.stdout.write(f"   ❌ DMs failed: {sample_results['dms_failed']}")
            else:
                self.stdout.write(f"   🔍 Would send DMs to {len(creators_with_apps)} creators")
        else:
            self.stdout.write("📭 No new sample applications found")
        
        # Show Discord service statistics
        self.stdout.write("\n4️⃣ Discord Service Statistics...")
        self.stdout.write("-" * 50)
        
        stats = discord_service.get_detailed_stats()
        self.stdout.write(f"📊 Discord DM Stats:")
        self.stdout.write(f"   📤 Total attempts: {stats['stats'].get('total_attempts', 0)}")
        self.stdout.write(f"   ✅ Successful sends: {stats['stats'].get('successful_sends', 0)}")
        self.stdout.write(f"   ⏳ Queued messages: {stats['stats'].get('queued_messages', 0)}")
        self.stdout.write(f"   🚫 Rate limit hits: {stats['stats'].get('rate_limit_hits', 0)}")
        self.stdout.write(f"   ❌ Failed sends: {stats['stats'].get('failed_sends', 0)}")
        self.stdout.write(f"   📋 Current queue size: {stats['current_queue_size']}")
        
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("✅ Discord DM Test Completed!"))
        
        self.stdout.write("\n📋 Next Steps:")
        self.stdout.write("1. Check Discord DM logs:")
        self.stdout.write("   python manage.py discord_logs_simple")
        self.stdout.write("2. Check the logs/discord_dm.log file")
        self.stdout.write("3. Verify DMs were received in Discord")
        if dry_run:
            self.stdout.write("4. Run without --dry-run to actually send DMs")
        self.stdout.write("5. Run actual cron job:")
        self.stdout.write("   python manage.py update_creator_metrics --summary")
