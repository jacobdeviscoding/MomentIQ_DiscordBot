"""
Django management command to view Discord DM logs
Usage: python manage.py discord_dm_logs [options]
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
import json
import sys
import os

# Add the src directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

try:
    from services.discord_dm_logger import DiscordDMLogger
    from core.models.discord_dm_log import DiscordDMLog, DiscordDMBatch
except ImportError:
    # Fallback for different project structures
    try:
        from src.services.discord_dm_logger import DiscordDMLogger
        from src.core.models.discord_dm_log import DiscordDMLog, DiscordDMBatch
    except ImportError:
        # Create mock classes if models don't exist yet
        class DiscordDMLogger:
            @staticmethod
            def get_batch_summary(batch_id):
                return {'error': 'DiscordDMLogger not available - run migrations first'}

            @staticmethod
            def get_recent_logs(hours, action=None, discord_id=None):
                return []

            @staticmethod
            def get_cron_job_history(cron_job_name, limit=10):
                return []

        class DiscordDMLog:
            @staticmethod
            def get_stats_for_period(hours):
                return {
                    'total_operations': 0,
                    'sent_count': 0,
                    'queued_count': 0,
                    'failed_count': 0,
                    'rate_limited_count': 0
                }

            @staticmethod
            def get_user_stats(discord_id, hours):
                return {
                    'total_operations': 0,
                    'sent_count': 0,
                    'queued_count': 0,
                    'failed_count': 0
                }

        class DiscordDMBatch:
            objects = None

            @property
            def is_completed(self):
                return True


class Command(BaseCommand):
    help = 'View Discord DM logs and statistics'

    def add_arguments(self, parser):
        parser.add_argument(
            '--hours',
            type=int,
            default=24,
            help='Number of hours to look back (default: 24)'
        )
        parser.add_argument(
            '--action',
            type=str,
            choices=['SENT', 'QUEUED', 'FAILED', 'RATE_LIMITED', 'EXCEPTION'],
            help='Filter by specific action'
        )
        parser.add_argument(
            '--discord-id',
            type=str,
            help='Filter by specific Discord user ID'
        )
        parser.add_argument(
            '--batch-id',
            type=str,
            help='Show details for specific batch ID'
        )
        parser.add_argument(
            '--cron-job',
            type=str,
            help='Show history for specific cron job'
        )
        parser.add_argument(
            '--stats-only',
            action='store_true',
            help='Show only statistics, not individual logs'
        )
        parser.add_argument(
            '--recent-batches',
            type=int,
            default=0,
            help='Show N most recent batches'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Discord DM Logs'))
        self.stdout.write('=' * 60)

        # Show specific batch details
        if options['batch_id']:
            self.show_batch_details(options['batch_id'])
            return

        # Show cron job history
        if options['cron_job']:
            self.show_cron_job_history(options['cron_job'])
            return

        # Show recent batches
        if options['recent_batches']:
            self.show_recent_batches(options['recent_batches'])
            return

        # Show general logs and stats
        self.show_general_logs(options)

    def show_batch_details(self, batch_id):
        """Show detailed information for a specific batch"""
        self.stdout.write(f"\n📊 Batch Details: {batch_id}")
        self.stdout.write('-' * 40)
        
        summary = DiscordDMLogger.get_batch_summary(batch_id)
        
        if 'error' in summary:
            self.stdout.write(self.style.ERROR(summary['error']))
            return
        
        batch_info = summary['batch_info']
        stats = summary['statistics']
        
        self.stdout.write(f"Cron Job: {batch_info['cron_job_name']}")
        self.stdout.write(f"Started: {batch_info['started_at']}")
        self.stdout.write(f"Completed: {batch_info['completed_at'] or 'In Progress'}")
        if batch_info['duration_seconds']:
            self.stdout.write(f"Duration: {batch_info['duration_seconds']:.1f} seconds")
        
        self.stdout.write(f"\n📈 Statistics:")
        self.stdout.write(f"  Total Users: {stats['total_users']}")
        self.stdout.write(f"  Total Messages: {stats['total_messages']}")
        self.stdout.write(f"  ✅ Sent: {stats['sent_count']}")
        self.stdout.write(f"  ⏳ Queued: {stats['queued_count']}")
        self.stdout.write(f"  ❌ Failed: {stats['failed_count']}")
        
        if summary['rate_limit_config']:
            self.stdout.write(f"\n⚙️ Rate Limit Config:")
            config = summary['rate_limit_config']
            for key, value in config.items():
                self.stdout.write(f"  {key}: {value}")
        
        self.stdout.write(f"\n📋 Actions Breakdown:")
        for action, count in summary['actions_breakdown'].items():
            if count > 0:
                self.stdout.write(f"  {action}: {count}")

    def show_cron_job_history(self, cron_job_name):
        """Show history for a specific cron job"""
        self.stdout.write(f"\n📅 Cron Job History: {cron_job_name}")
        self.stdout.write('-' * 40)
        
        history = DiscordDMLogger.get_cron_job_history(cron_job_name, limit=10)
        
        if not history:
            self.stdout.write("No batches found for this cron job")
            return
        
        for batch in history:
            status = "✅ Completed" if batch['is_completed'] else "🔄 In Progress"
            duration = f" ({batch['duration_seconds']:.1f}s)" if batch['duration_seconds'] else ""
            
            self.stdout.write(f"\n{batch['batch_id']} - {status}{duration}")
            self.stdout.write(f"  Started: {batch['started_at']}")
            self.stdout.write(f"  Messages: {batch['total_messages']} | Sent: {batch['sent_count']} | Queued: {batch['queued_count']} | Failed: {batch['failed_count']}")

    def show_recent_batches(self, limit):
        """Show recent batches across all cron jobs"""
        self.stdout.write(f"\n📊 {limit} Most Recent Batches")
        self.stdout.write('-' * 40)
        
        batches = DiscordDMBatch.objects.order_by('-started_at')[:limit]
        
        for batch in batches:
            status = "✅ Completed" if batch.is_completed else "🔄 In Progress"
            duration = f" ({batch.duration_seconds:.1f}s)" if batch.duration_seconds else ""
            
            self.stdout.write(f"\n{batch.cron_job_name} - {batch.batch_id}")
            self.stdout.write(f"  {status}{duration} | Started: {batch.started_at.strftime('%Y-%m-%d %H:%M:%S')}")
            self.stdout.write(f"  Messages: {batch.total_messages} | Sent: {batch.sent_count} | Queued: {batch.queued_count} | Failed: {batch.failed_count}")

    def show_general_logs(self, options):
        """Show general logs and statistics"""
        hours = options['hours']
        action = options['action']
        discord_id = options['discord_id']
        stats_only = options['stats_only']
        
        # Show overall statistics
        self.stdout.write(f"\n📊 Statistics (Last {hours} hours)")
        self.stdout.write('-' * 40)
        
        stats = DiscordDMLog.get_stats_for_period(hours)
        self.stdout.write(f"Total Operations: {stats['total_operations']}")
        self.stdout.write(f"✅ Sent: {stats['sent_count']}")
        self.stdout.write(f"⏳ Queued: {stats['queued_count']}")
        self.stdout.write(f"❌ Failed: {stats['failed_count']}")
        self.stdout.write(f"🚫 Rate Limited: {stats['rate_limited_count']}")
        
        if discord_id:
            user_stats = DiscordDMLog.get_user_stats(discord_id, hours)
            self.stdout.write(f"\n👤 User {discord_id} Statistics:")
            self.stdout.write(f"  Total Operations: {user_stats['total_operations']}")
            self.stdout.write(f"  ✅ Sent: {user_stats['sent_count']}")
            self.stdout.write(f"  ⏳ Queued: {user_stats['queued_count']}")
            self.stdout.write(f"  ❌ Failed: {user_stats['failed_count']}")
        
        if not stats_only:
            # Show recent logs
            self.stdout.write(f"\n📋 Recent Logs (Last {hours} hours)")
            self.stdout.write('-' * 40)
            
            logs = DiscordDMLogger.get_recent_logs(hours, action, discord_id)
            
            if not logs:
                self.stdout.write("No logs found for the specified criteria")
                return
            
            for log in logs[:20]:  # Show only first 20
                timestamp = log['timestamp'][:19].replace('T', ' ')
                action_emoji = {
                    'SENT': '✅',
                    'QUEUED': '⏳',
                    'FAILED': '❌',
                    'RATE_LIMITED': '🚫',
                    'EXCEPTION': '💥'
                }.get(log['action'], '❓')
                
                self.stdout.write(f"{action_emoji} {timestamp} | {log['discord_id']} | {log['action']}")
                self.stdout.write(f"    {log['embed_title'][:60]}{'...' if len(log['embed_title']) > 60 else ''}")
                if log['details']:
                    self.stdout.write(f"    Details: {log['details'][:100]}{'...' if len(log['details']) > 100 else ''}")
                self.stdout.write("")
            
            if len(logs) > 20:
                self.stdout.write(f"... and {len(logs) - 20} more logs")

        self.stdout.write(self.style.SUCCESS(f"\n✅ Discord DM logs displayed"))
