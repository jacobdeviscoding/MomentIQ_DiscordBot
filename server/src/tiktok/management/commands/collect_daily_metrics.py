"""
Django management command to manually collect daily metrics.
"""

from datetime import date
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from tiktok.services.daily_metrics import DailyMetricsService


class Command(BaseCommand):
    help = 'Collect daily metrics for historical tracking'

    def add_arguments(self, parser):
        parser.add_argument(
            '--date',
            type=str,
            help='Date to collect metrics for (YYYY-MM-DD). Defaults to today.',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output',
        )

    def handle(self, *args, **options):
        start_time = timezone.now()
        
        # Parse target date
        target_date = None
        if options['date']:
            try:
                target_date = date.fromisoformat(options['date'])
            except ValueError:
                raise CommandError(f"Invalid date format: {options['date']}. Use YYYY-MM-DD.")
        else:
            target_date = timezone.now().date()
        
        if options['verbose']:
            self.stdout.write("📊 Daily Metrics Collection")
            self.stdout.write("=" * 50)
            self.stdout.write(f"🗓️ Target Date: {target_date}")
            self.stdout.write(f"🕐 Started at: {start_time}")
        
        try:
            # Collect metrics
            service = DailyMetricsService()
            result = service.collect_daily_metrics(target_date)
            
            # Display results
            end_time = timezone.now()
            duration = end_time - start_time
            
            if options['verbose']:
                self.stdout.write("\n" + "="*60)
            
            if result['success']:
                self.stdout.write(
                    self.style.SUCCESS("🎉 DAILY METRICS COLLECTION COMPLETED SUCCESSFULLY")
                )
                
                if options['verbose']:
                    self.stdout.write(f"\n📊 Collected Metrics for {result['date']}:")
                    metrics = result['metrics']
                    self.stdout.write(f"  👥 Total Creators: {metrics['total_creators']:,}")
                    self.stdout.write(f"  🔄 Total Products Substituted: {metrics['total_products_substituted']:,}")
                    self.stdout.write(f"  📦 Total Products in System: {metrics['total_products_in_system']:,}")
                    self.stdout.write(f"  📊 Avg Products Per Creator: {metrics['avg_products_per_creator']}")
                    self.stdout.write(f"  💰 GMV Generated: {metrics['gmv_currency']} {metrics['gmv_generated']:,.2f}")
                    
                    if result.get('growth'):
                        growth = result['growth']
                        self.stdout.write(f"\n📈 Growth Metrics:")
                        if growth['creators_growth'] is not None:
                            self.stdout.write(f"  👥 Creators Growth: {growth['creators_growth']:+d}")
                        if growth['products_substituted_growth'] is not None:
                            self.stdout.write(f"  🔄 Products Substituted Growth: {growth['products_substituted_growth']:+d}")
                        if growth['products_in_system_growth'] is not None:
                            self.stdout.write(f"  📦 Products in System Growth: {growth['products_in_system_growth']:+d}")
                        if growth['gmv_growth'] is not None:
                            self.stdout.write(f"  💰 GMV Growth: {metrics['gmv_currency']} {growth['gmv_growth']:+,.2f}")
                    
                    self.stdout.write(f"\n🆔 Metric Record ID: {result['metric_id']}")
                    self.stdout.write(f"⏱️ Processing Time: {duration.total_seconds():.2f}s")
                
            else:
                self.stdout.write(
                    self.style.ERROR("❌ DAILY METRICS COLLECTION FAILED")
                )
                self.stdout.write(f"Error: {result.get('error', 'Unknown error')}")
                
                if options['verbose']:
                    self.stdout.write(f"⏱️ Processing Time: {duration.total_seconds():.2f}s")
                
                raise CommandError("Metrics collection failed")
            
            if options['verbose']:
                self.stdout.write("\n" + "="*60)
                self.stdout.write("📋 Available commands:")
                self.stdout.write("   - python manage.py collect_daily_metrics")
                self.stdout.write("   - python manage.py collect_daily_metrics --date 2025-10-28")
                self.stdout.write("   - python manage.py collect_daily_metrics --verbose")
                self.stdout.write("\n🔧 Celery task name: collect_daily_metrics")
                self.stdout.write("🕐 Scheduled to run daily at GMT+0 00:30 AM")
                
        except Exception as e:
            end_time = timezone.now()
            duration = end_time - start_time
            
            self.stdout.write(
                self.style.ERROR("❌ UNEXPECTED ERROR DURING METRICS COLLECTION")
            )
            self.stdout.write(f"Error: {str(e)}")
            
            if options['verbose']:
                self.stdout.write(f"⏱️ Processing Time: {duration.total_seconds():.2f}s")
                import traceback
                self.stdout.write(f"\n🔍 Full traceback:")
                self.stdout.write(traceback.format_exc())
            
            raise CommandError(f"Unexpected error: {str(e)}")
        
        self.stdout.write("\n🎉 Daily metrics collection finished!")
