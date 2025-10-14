"""
Django management command to test Discord notifications for showcase updates.
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from datetime import datetime, timedelta
import os

from services.discord_notifications import DiscordNotificationService
from tiktok.models import ShowcaseUpdate


class Command(BaseCommand):
    help = 'Test Discord notifications for showcase product updates'

    def add_arguments(self, parser):
        parser.add_argument(
            '--test-connection',
            action='store_true',
            help='Test Discord bot connection and channel access',
        )
        parser.add_argument(
            '--test-single',
            action='store_true',
            help='Test sending a single showcase update notification',
        )
        parser.add_argument(
            '--test-bulk',
            action='store_true',
            help='Test sending a bulk summary notification',
        )
        parser.add_argument(
            '--create-test-data',
            action='store_true',
            help='Create test ShowcaseUpdate record for testing',
        )
        parser.add_argument(
            '--cleanup',
            action='store_true',
            help='Clean up test ShowcaseUpdate records',
        )
        parser.add_argument(
            '--discord-id',
            type=str,
            default=os.getenv('TEST_DISCORD_ID', '712070762927751178'),
            help='Discord ID to use for test data',
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Run all tests',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🧪 Discord Notification Service Tests')
        )
        self.stdout.write('=' * 60)
        
        # Check environment variables
        discord_token = os.getenv('DISCORD_TOKEN')
        channel_id = os.getenv('CHANNEL_ID')
        
        if not discord_token:
            raise CommandError('❌ DISCORD_TOKEN environment variable not set')

        if not channel_id:
            raise CommandError('❌ CHANNEL_ID environment variable not set')

        self.stdout.write(f"🤖 Discord Token: {'Set' if discord_token else 'Not set'}")
        self.stdout.write(f"📢 Channel ID: {'Set' if channel_id else 'Not set'}")
        self.stdout.write('')
        
        discord_service = DiscordNotificationService()
        
        # Run tests based on options
        if options['all']:
            self.test_connection(discord_service)
            test_update = self.create_test_data(options['discord_id'])
            if test_update:
                self.test_single_notification(discord_service, test_update)
            self.test_bulk_notification(discord_service)
            self.cleanup_test_data(options['discord_id'])
        else:
            if options['test_connection']:
                self.test_connection(discord_service)
            
            if options['create_test_data']:
                self.create_test_data(options['discord_id'])
            
            if options['test_single']:
                # Find or create test data
                test_update = ShowcaseUpdate.objects.filter(
                    creator="test_creator",
                    discord_id=options['discord_id']
                ).first()
                
                if not test_update:
                    self.stdout.write(
                        self.style.WARNING('⚠️ No test data found. Creating test ShowcaseUpdate...')
                    )
                    test_update = self.create_test_data(options['discord_id'])
                
                if test_update:
                    self.test_single_notification(discord_service, test_update)
            
            if options['test_bulk']:
                self.test_bulk_notification(discord_service)
            
            if options['cleanup']:
                self.cleanup_test_data(options['discord_id'])
        
        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS('🎉 Discord notification tests completed!')
        )

    def test_connection(self, discord_service):
        """Test Discord bot connection."""
        self.stdout.write('🔗 Testing Discord Connection...')
        
        connection_ok = discord_service.test_connection()
        
        if connection_ok:
            self.stdout.write(
                self.style.SUCCESS('✅ Discord connection successful!')
            )
            self.stdout.write('   - Bot authentication: OK')
            self.stdout.write('   - Channel access: OK')
        else:
            self.stdout.write(
                self.style.ERROR('❌ Discord connection failed!')
            )
            self.stdout.write('   Check your DISCORD_TOKEN and CHANNEL_ID')
        
        self.stdout.write('')
        return connection_ok

    def create_test_data(self, discord_id):
        """Create test ShowcaseUpdate record."""
        self.stdout.write('📝 Creating Test ShowcaseUpdate Record...')

        try:
            from tiktok.models import AffiliateLink, SampleProductMatch

            # Step 1: Create a test SampleProductMatch record (required for AffiliateLink)
            test_sample_match = SampleProductMatch.objects.create(
                creator="test_creator",
                discord_id=discord_id,
                product_id="1729466614083719776",
                product_name="Luna Lace Bralette - Premium Quality Test Product",
                shop_name="JadyK Fashion Store",
                campaign_id="test_campaign_123",
                sample_commission_rate=1500,  # 15.00%
                campaign_total_commission_rate=2500,  # 25.00%
                match_status="ACTIVE"
            )

            self.stdout.write(f'✅ Created test SampleProductMatch: ID {test_sample_match.id}')

            # Step 2: Create a test AffiliateLink record (required for ShowcaseUpdate)
            test_affiliate_link = AffiliateLink.objects.create(
                product_id="1729466614083719776",
                campaign_id="test_campaign_123",
                affiliate_link="https://affiliate-us.tiktok.com/api/v1/share/test123456789",
                link_id="test_link_123",
                used_commission_rate=2500,  # 25.00%
                used_in_showcase=True,
                showcase_updated_at=timezone.now(),
                sample_product_match=test_sample_match  # Link to SampleProductMatch
            )

            self.stdout.write(f'✅ Created test AffiliateLink: ID {test_affiliate_link.id}')

            # Step 3: Create ShowcaseUpdate with proper foreign keys
            test_update = ShowcaseUpdate.objects.create(
                creator="test_creator",
                discord_id=discord_id,
                product_id="1729466614083719776",
                product_name="Luna Lace Bralette - Premium Quality Test Product",
                shop_name="JadyK Fashion Store",
                old_commission_rate=1500,  # 15.00%
                new_commission_rate=2500,  # 25.00%
                commission_improvement=1000,  # 10.00%
                affiliate_link="https://affiliate-us.tiktok.com/api/v1/share/test123456789",
                link_id="test_link_123",
                replacement_status='COMPLETED',
                replacement_method='AUTOMATIC',
                remove_api_success=True,
                add_api_success=True,
                replacement_started_at=timezone.now(),
                replacement_completed_at=timezone.now(),
                affiliate_link_record=test_affiliate_link,  # Link to the AffiliateLink record
                sample_product_match=test_sample_match  # Link to the SampleProductMatch record
            )
            
            self.stdout.write(
                self.style.SUCCESS(f'✅ Created test ShowcaseUpdate: ID {test_update.id}')
            )
            self.stdout.write(f'   Creator: {test_update.creator}')
            self.stdout.write(f'   Product: {test_update.product_name}')
            self.stdout.write(f'   Commission: {test_update.old_commission_rate/100:.2f}% → {test_update.new_commission_rate/100:.2f}%')
            self.stdout.write('')
            
            return test_update
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error creating test ShowcaseUpdate: {e}')
            )
            return None

    def test_single_notification(self, discord_service, showcase_update):
        """Test single showcase update notification."""
        self.stdout.write('📢 Testing Single Showcase Update Notification...')
        
        self.stdout.write(f'📤 Sending notification for ShowcaseUpdate ID: {showcase_update.id}')
        self.stdout.write(f'   Creator: {showcase_update.creator}')
        self.stdout.write(f'   Product: {showcase_update.product_name}')
        self.stdout.write(f'   Commission: {showcase_update.old_commission_rate/100:.2f}% → {showcase_update.new_commission_rate/100:.2f}%')
        
        success = discord_service.send_showcase_update_notification(showcase_update)
        
        if success:
            self.stdout.write(
                self.style.SUCCESS('✅ Single notification sent successfully!')
            )
            self.stdout.write(f'   Check Discord channel: {discord_service.channel_id}')
        else:
            self.stdout.write(
                self.style.ERROR('❌ Failed to send single notification')
            )
        
        self.stdout.write('')

    def test_bulk_notification(self, discord_service):
        """Test bulk summary notification."""
        self.stdout.write('📊 Testing Bulk Summary Notification...')
        
        # Get recent ShowcaseUpdate records
        recent_updates = ShowcaseUpdate.objects.filter(
            replacement_status='COMPLETED'
        ).order_by('-replacement_completed_at')[:5]
        
        if not recent_updates.exists():
            self.stdout.write(
                self.style.WARNING('⚠️ No completed ShowcaseUpdate records found for bulk testing')
            )
            return
        
        self.stdout.write(f'📤 Sending bulk summary for {recent_updates.count()} updates:')
        for update in recent_updates:
            self.stdout.write(f'   • {update.creator}: {update.old_commission_rate/100:.2f}% → {update.new_commission_rate/100:.2f}%')
        
        success = discord_service.send_bulk_update_summary(
            list(recent_updates), 
            recent_updates.count()
        )
        
        if success:
            self.stdout.write(
                self.style.SUCCESS('✅ Bulk summary sent successfully!')
            )
            self.stdout.write(f'   Check Discord channel: {discord_service.channel_id}')
        else:
            self.stdout.write(
                self.style.ERROR('❌ Failed to send bulk summary')
            )
        
        self.stdout.write('')

    def cleanup_test_data(self, discord_id):
        """Clean up test ShowcaseUpdate records."""
        self.stdout.write('🧹 Cleaning Up Test Data...')

        try:
            from tiktok.models import AffiliateLink, SampleProductMatch

            # Delete test ShowcaseUpdate records (this will cascade to related records)
            showcase_deleted = ShowcaseUpdate.objects.filter(
                creator="test_creator",
                discord_id=discord_id
            ).delete()[0]

            # Delete test AffiliateLink records
            affiliate_deleted = AffiliateLink.objects.filter(
                product_id="1729466614083719776",
                campaign_id="test_campaign_123"
            ).delete()[0]

            # Delete test SampleProductMatch records
            sample_deleted = SampleProductMatch.objects.filter(
                creator="test_creator",
                discord_id=discord_id,
                product_id="1729466614083719776"
            ).delete()[0]

            self.stdout.write(
                self.style.SUCCESS(f'✅ Cleaned up {showcase_deleted} test ShowcaseUpdate records')
            )
            self.stdout.write(
                self.style.SUCCESS(f'✅ Cleaned up {affiliate_deleted} test AffiliateLink records')
            )
            self.stdout.write(
                self.style.SUCCESS(f'✅ Cleaned up {sample_deleted} test SampleProductMatch records')
            )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error cleaning up test data: {e}')
            )
