from django.core.management.base import BaseCommand
from django.db import transaction
from datetime import datetime, date
from typing import Dict, List

from tiktok.models import TTCreator
from tiktok.tables.sample_applications import SampleApplication, NewSampleApplication
from tiktok.tables.showcase_products import ShowcaseProduct
from tiktok.services.showcase_products import ShowcaseProductService
from core.logger import logger


class Command(BaseCommand):
    help = 'Rebuild NewSampleApplication table with correct commission rates from existing data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview changes without making them',
        )
        parser.add_argument(
            '--discord-id',
            type=str,
            help='Process only specific creator (Discord ID)',
        )
        parser.add_argument(
            '--date',
            type=str,
            help='Process specific date (YYYY-MM-DD format, default: today)',
        )

    def handle(self, *args, **options):
        dry_run = options.get('dry_run', False)
        discord_id = options.get('discord_id')
        date_str = options.get('date')
        
        # Parse date
        if date_str:
            try:
                target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                self.stdout.write(
                    self.style.ERROR('Invalid date format. Use YYYY-MM-DD')
                )
                return
        else:
            target_date = date.today()

        self.stdout.write('🔧 NewSampleApplication Table Rebuild')
        self.stdout.write('=' * 50)
        
        if dry_run:
            self.stdout.write(self.style.WARNING('🔍 DRY RUN MODE: No changes will be made'))
        
        if discord_id:
            self.stdout.write(f'👤 Processing only creator: {discord_id}')
        else:
            self.stdout.write('👥 Processing all creators')
            
        self.stdout.write(f'📅 Target date: {target_date}')
        self.stdout.write('')

        try:
            result = self._rebuild_new_sample_applications(
                discord_id=discord_id,
                target_date=target_date,
                dry_run=dry_run
            )
            
            if result['status'] == 'completed':
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✅ Rebuild completed! '
                        f'Removed: {result["removed_count"]}, '
                        f'Created: {result["created_count"]}, '
                        f'Creators: {result["creators_processed"]}'
                    )
                )
                
                failed_creators = result.get('failed_creators', [])
                if failed_creators:
                    self.stdout.write(
                        self.style.WARNING(f'⚠️ {len(failed_creators)} creators failed:')
                    )
                    for failed in failed_creators[:5]:  # Show first 5
                        self.stdout.write(f'   - {failed["discord_id"]}: {failed["error"]}')
            else:
                self.stdout.write(
                    self.style.ERROR('❌ Rebuild failed')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Script failed: {e}')
            )

    def _get_commission_rates_for_creator(self, discord_id: str) -> Dict[str, int]:
        """Get commission rates from ShowcaseProduct table for a creator."""
        try:
            showcase_service = ShowcaseProductService()
            commission_rates = showcase_service.get_commission_rates_map_for_creator(discord_id)
            
            logger.info(f"📊 Found commission rates for {len(commission_rates)} products (creator: {discord_id})")
            return commission_rates
        except Exception as e:
            logger.error(f"❌ Error getting commission rates for {discord_id}: {e}")
            return {}

    def _get_sample_applications_by_date(self, target_date: date, discord_id: str = None) -> List[SampleApplication]:
        """Get sample applications from SampleApplication table by date."""
        query = SampleApplication.objects.filter(created_at__date=target_date)
        if discord_id:
            query = query.filter(discord_id=discord_id)
        
        applications = list(query.select_related('creator'))
        logger.info(f"🔍 Found {len(applications)} sample applications from {target_date}")
        return applications

    def _remove_new_sample_applications_by_date(self, target_date: date, discord_id: str = None, dry_run: bool = False):
        """Remove entries from NewSampleApplication table by date."""
        query = NewSampleApplication.objects.filter(detected_at__date=target_date)
        if discord_id:
            query = query.filter(discord_id=discord_id)
        
        count = query.count()
        
        if dry_run:
            logger.info(f"🔍 DRY RUN: Would remove {count} entries from NewSampleApplication table")
            return count
        
        if count > 0:
            deleted_count, _ = query.delete()
            logger.info(f"🗑️ Removed {deleted_count} entries from NewSampleApplication table")
            return deleted_count
        else:
            logger.info("📝 No entries to remove from NewSampleApplication table")
            return 0

    def _rebuild_new_sample_applications(self, discord_id: str = None, target_date: date = None, dry_run: bool = False):
        """Main function to rebuild NewSampleApplication table."""
        
        if target_date is None:
            target_date = date.today()
        
        logger.info(f"🚀 Starting NewSampleApplication table rebuild for {target_date}...")
        logger.info("=" * 60)
        
        if dry_run:
            logger.info("🔍 DRY RUN MODE: No changes will be made")
        
        # Step 1: Remove entries from NewSampleApplication table
        logger.info(f"📝 Step 1: Removing {target_date} entries from NewSampleApplication table...")
        removed_count = self._remove_new_sample_applications_by_date(target_date, discord_id, dry_run)
        
        # Step 2: Get sample applications by date
        logger.info(f"📝 Step 2: Getting sample applications from {target_date}...")
        sample_applications = self._get_sample_applications_by_date(target_date, discord_id)
        
        if not sample_applications:
            logger.info(f"✅ No sample applications found for {target_date}. Nothing to rebuild.")
            return {
                "status": "completed",
                "removed_count": removed_count,
                "processed_count": 0,
                "created_count": 0,
                "creators_processed": 0
            }
        
        # Group by creator
        creators_apps = {}
        for app in sample_applications:
            creator_discord_id = app.discord_id
            if creator_discord_id not in creators_apps:
                creators_apps[creator_discord_id] = []
            creators_apps[creator_discord_id].append(app)
        
        logger.info(f"📊 Found applications for {len(creators_apps)} creators")
        
        # Step 3: Process each creator
        logger.info("📝 Step 3: Processing each creator...")
        
        total_processed = 0
        total_created = 0
        successful_creators = 0
        failed_creators = []
        
        for creator_discord_id, apps in creators_apps.items():
            try:
                logger.info(f"👤 Processing creator {creator_discord_id} ({len(apps)} applications)...")
                
                # Get creator object
                try:
                    creator = TTCreator.objects.get(discord_id__discord_id=creator_discord_id)
                except TTCreator.DoesNotExist:
                    logger.error(f"❌ Creator not found for Discord ID: {creator_discord_id}")
                    failed_creators.append({
                        "discord_id": creator_discord_id,
                        "error": "Creator not found"
                    })
                    continue
                
                # Get commission rates for this creator
                commission_rates = self._get_commission_rates_for_creator(creator_discord_id)
                
                if not commission_rates:
                    logger.warning(f"⚠️ No commission rates found for creator {creator.username}")
                
                # Process each application
                created_for_creator = 0
                
                with transaction.atomic():
                    for app in apps:
                        total_processed += 1
                        
                        # Get commission rate for this product
                        commission_rate = commission_rates.get(str(app.sample_product_id))
                        
                        if commission_rate:
                            logger.debug(f"💰 Found commission rate {commission_rate} for product {app.sample_product_id}")
                        else:
                            logger.warning(f"⚠️ No commission rate found for product {app.sample_product_id}")
                        
                        if not dry_run:
                            # Create NewSampleApplication entry
                            new_app, created = NewSampleApplication.objects.get_or_create(
                                creator=creator,
                                sample_application_id=app.sample_application_id,
                                defaults={
                                    'discord_id': creator_discord_id,
                                    'sample_product_id': app.sample_product_id,
                                    'sku_id': app.sku_id,
                                    'product_title': app.product_title,
                                    'status': app.status,
                                    'sku_sale_property_value_names': app.sku_sale_property_value_names,
                                    'commission_rate': commission_rate,
                                    'sync_run_id': f"rebuild_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                                    'sample_application_record': app,
                                    'detected_at': datetime.now()
                                }
                            )
                            
                            if created:
                                total_created += 1
                                created_for_creator += 1
                                logger.debug(f"✅ Created NewSampleApplication for app {app.sample_application_id}")
                            else:
                                logger.debug(f"📝 NewSampleApplication already exists for app {app.sample_application_id}")
                        else:
                            # Dry run - just count
                            total_created += 1
                            created_for_creator += 1
                
                successful_creators += 1
                logger.info(f"✅ Processed creator {creator.username}: {created_for_creator} new entries created")
                
            except Exception as e:
                logger.error(f"❌ Error processing creator {creator_discord_id}: {e}")
                failed_creators.append({
                    "discord_id": creator_discord_id,
                    "error": str(e)
                })
        
        # Summary
        logger.info("=" * 60)
        logger.info(f"🎉 NewSampleApplication table rebuild completed for {target_date}!")
        logger.info(f"📊 Summary:")
        logger.info(f"   - Removed entries: {removed_count}")
        logger.info(f"   - Applications processed: {total_processed}")
        logger.info(f"   - New entries created: {total_created}")
        logger.info(f"   - Creators processed: {successful_creators}")
        
        if failed_creators:
            logger.warning(f"⚠️ {len(failed_creators)} creators failed:")
            for failed in failed_creators:
                logger.warning(f"   - {failed['discord_id']}: {failed['error']}")
        
        return {
            "status": "completed",
            "removed_count": removed_count,
            "processed_count": total_processed,
            "created_count": total_created,
            "creators_processed": successful_creators,
            "failed_creators": failed_creators
        }
