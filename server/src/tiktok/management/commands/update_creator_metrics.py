"""
Django management command to update creator metrics
Usage: python manage.py update_creator_metrics [options]
"""

from django.core.management.base import BaseCommand
from services.creator_metrics_service import CreatorMetricsService
from core.logger import logger
import json


class Command(BaseCommand):
    help = 'Update per-creator metrics (products substituted and GMV generated)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--all-time',
            action='store_true',
            help='Update metrics for all time (default: incremental update)'
        )
        parser.add_argument(
            '--days-back',
            type=int,
            help='Number of days to look back for updates (overrides --all-time)'
        )
        parser.add_argument(
            '--recent-hours',
            type=int,
            default=24,
            help='Only update creators with updates in last N hours (default: 24)'
        )
        parser.add_argument(
            '--creator-id',
            type=int,
            help='Update metrics for specific creator ID only'
        )
        parser.add_argument(
            '--discord-id',
            type=str,
            help='Update metrics for specific Discord ID only'
        )
        parser.add_argument(
            '--summary',
            action='store_true',
            help='Show creator metrics summary after update'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🚀 Creator Metrics Update'))
        self.stdout.write('=' * 60)

        # Initialize service
        metrics_service = CreatorMetricsService()

        try:
            # Handle specific creator updates
            if options['creator_id'] or options['discord_id']:
                self.update_specific_creator(metrics_service, options)
                return

            # Handle different update modes
            if options['all_time']:
                self.stdout.write("📊 Updating metrics for all creators (all time)...")
                results = metrics_service.update_all_creator_metrics()
                
            elif options['days_back']:
                days = options['days_back']
                self.stdout.write(f"📊 Updating metrics for all creators (last {days} days)...")
                results = metrics_service.update_all_creator_metrics(days_back=days)
                
            else:
                # Default: incremental update for creators with recent updates
                hours = options['recent_hours']
                self.stdout.write(f"📊 Updating metrics for creators with updates in last {hours} hours...")
                results = metrics_service.update_metrics_for_recent_updates(hours=hours)

            # Display results
            self.display_results(results)

            # Show summary if requested
            if options['summary']:
                self.show_creator_summary(metrics_service)

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Error updating creator metrics: {e}"))
            logger.error(f"Creator metrics update failed: {e}")
            raise

    def update_specific_creator(self, metrics_service, options):
        """Update metrics for a specific creator"""
        from tiktok.models import TTCreator
        
        try:
            if options['creator_id']:
                creator = TTCreator.objects.get(id=options['creator_id'])
                self.stdout.write(f"📊 Updating metrics for creator ID {options['creator_id']} ({creator.username})...")
                
            elif options['discord_id']:
                creator = TTCreator.objects.get(discord_id__id=options['discord_id'])
                self.stdout.write(f"📊 Updating metrics for Discord ID {options['discord_id']} ({creator.username})...")

            # Update the specific creator
            days_back = options.get('days_back')
            metrics_service.update_creator_metrics(creator, days_back)
            
            self.stdout.write(self.style.SUCCESS(f"✅ Updated metrics for {creator.username}:"))
            self.stdout.write(f"   Products Substituted: {creator.products_substituted}")
            self.stdout.write(f"   GMV Generated: ${creator.gmv_generated}")
            self.stdout.write(f"   Last Updated: {creator.metrics_last_updated}")

        except TTCreator.DoesNotExist:
            self.stdout.write(self.style.ERROR("❌ Creator not found"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Error updating creator: {e}"))

    def display_results(self, results):
        """Display update results"""
        self.stdout.write(f"\n📊 Update Results:")
        self.stdout.write(f"   Creators Updated: {results['creators_updated']}")
        self.stdout.write(f"   Total Products Substituted: {results['total_products_substituted']}")
        self.stdout.write(f"   Total GMV Generated: ${results['total_gmv_generated']}")
        
        if results['errors']:
            self.stdout.write(f"   ❌ Errors: {len(results['errors'])}")
            for error in results['errors'][:5]:  # Show first 5 errors
                self.stdout.write(f"      {error}")
            if len(results['errors']) > 5:
                self.stdout.write(f"      ... and {len(results['errors']) - 5} more errors")

    def show_creator_summary(self, metrics_service):
        """Show creator metrics summary"""
        self.stdout.write(f"\n📋 Creator Metrics Summary:")
        self.stdout.write('-' * 60)
        
        summary = metrics_service.get_creator_metrics_summary()
        
        if not summary:
            self.stdout.write("No creators with metrics found")
            return

        # Show top 10 creators by GMV
        self.stdout.write("🏆 Top Creators by GMV Generated:")
        for i, creator in enumerate(summary[:10], 1):
            username = creator['username'] or creator['discord_username'] or 'Unknown'
            self.stdout.write(
                f"   {i:2d}. {username:<20} | "
                f"Products: {creator['products_substituted']:3d} | "
                f"GMV: ${creator['gmv_generated']:8.2f} | "
                f"Avg: ${creator['avg_gmv_per_product']:6.2f}"
            )

        # Show totals
        total_products = sum(c['products_substituted'] for c in summary)
        total_gmv = sum(c['gmv_generated'] for c in summary)
        
        self.stdout.write(f"\n📊 Overall Totals:")
        self.stdout.write(f"   Active Creators: {len(summary)}")
        self.stdout.write(f"   Total Products Substituted: {total_products}")
        self.stdout.write(f"   Total GMV Generated: ${total_gmv:.2f}")
        if total_products > 0:
            self.stdout.write(f"   Average GMV per Product: ${total_gmv/total_products:.2f}")

        self.stdout.write(self.style.SUCCESS(f"\n✅ Creator metrics summary displayed"))
