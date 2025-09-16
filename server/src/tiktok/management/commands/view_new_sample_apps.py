from django.core.management.base import BaseCommand
from tiktok.models import NewSampleApplication, TTCreator
from core.models import User
from django.utils import timezone
from datetime import timedelta


class Command(BaseCommand):
    help = 'View NEW sample applications that were detected'

    def add_arguments(self, parser):
        parser.add_argument(
            '--creator-id',
            type=str,
            help='Discord ID of specific creator to view',
        )
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Number of days to look back (default: 7)',
        )
        parser.add_argument(
            '--unsent-only',
            action='store_true',
            help='Show only NEW applications where notification was not sent',
        )

    def handle(self, *args, **options):
        days_back = options['days']
        creator_id = options['creator_id']
        unsent_only = options['unsent_only']
        
        # Calculate date range
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days_back)
        
        self.stdout.write(
            self.style.SUCCESS(f'🔍 Viewing NEW Sample Applications (last {days_back} days)')
        )
        
        # Build query
        queryset = NewSampleApplication.objects.filter(
            detected_at__gte=start_date,
            detected_at__lte=end_date
        )
        
        if creator_id:
            queryset = queryset.filter(discord_id=creator_id)
            
        if unsent_only:
            queryset = queryset.filter(notification_sent=False)
            
        queryset = queryset.order_by('-detected_at')
        
        total_count = queryset.count()
        self.stdout.write(f"📊 Found {total_count} NEW sample applications")
        
        if total_count == 0:
            self.stdout.write("ℹ️  No NEW sample applications found in the specified criteria")
            return
            
        # Group by creator
        creators_data = {}
        for new_app in queryset:
            creator_key = f"{new_app.creator.username} ({new_app.discord_id})"
            if creator_key not in creators_data:
                creators_data[creator_key] = []
            creators_data[creator_key].append(new_app)
        
        # Display results
        for creator_key, apps in creators_data.items():
            self.stdout.write(f"\n👤 Creator: {creator_key}")
            self.stdout.write(f"   📈 NEW Applications: {len(apps)}")
            
            for app in apps:
                notification_status = "✅ Sent" if app.notification_sent else "❌ Not Sent"
                self.stdout.write(f"   🆕 App ID: {app.sample_application_id}")
                self.stdout.write(f"      🛍️  Product ID: {app.sample_product_id}")
                self.stdout.write(f"      📦 SKU: {app.sku_id}")
                self.stdout.write(f"      📝 Title: {app.product_title}")
                self.stdout.write(f"      📊 Status: {app.status}")
                self.stdout.write(f"      🕐 Detected: {app.detected_at}")
                self.stdout.write(f"      🔔 Notification: {notification_status}")
                self.stdout.write(f"      🆔 Sync Run: {app.sync_run_id}")
                if app.sku_sale_property_value_names:
                    self.stdout.write(f"      🏷️  Properties: {app.sku_sale_property_value_names}")
                self.stdout.write("      ---")
        
        # Summary statistics
        self.stdout.write(f"\n📊 SUMMARY:")
        self.stdout.write(f"   📈 Total NEW applications: {total_count}")
        self.stdout.write(f"   👥 Creators affected: {len(creators_data)}")
        
        sent_count = queryset.filter(notification_sent=True).count()
        unsent_count = queryset.filter(notification_sent=False).count()
        self.stdout.write(f"   ✅ Notifications sent: {sent_count}")
        self.stdout.write(f"   ❌ Notifications pending: {unsent_count}")
        
        # Show recent sync runs
        recent_sync_runs = (
            queryset.values('sync_run_id', 'detected_at')
            .distinct()
            .order_by('-detected_at')[:5]
        )
        
        if recent_sync_runs:
            self.stdout.write(f"\n🔄 Recent Sync Runs:")
            for run in recent_sync_runs:
                run_count = queryset.filter(sync_run_id=run['sync_run_id']).count()
                self.stdout.write(f"   🆔 {run['sync_run_id']}: {run_count} NEW apps at {run['detected_at']}")

        self.stdout.write(
            self.style.SUCCESS('\n🎉 View completed!')
        )
