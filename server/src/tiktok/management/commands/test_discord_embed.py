"""
Django management command to test Discord embed notifications.
"""

import os
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from tiktok.models import ShowcaseUpdate
from services.discord_notifications import DiscordNotificationService


class Command(BaseCommand):
    help = 'Test Discord embed notification with sample data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--test-connection',
            action='store_true',
            help='Test Discord connection only'
        )
        parser.add_argument(
            '--use-existing',
            action='store_true',
            help='Use existing ShowcaseUpdate record if available'
        )
        parser.add_argument(
            '--create-sample',
            action='store_true',
            help='Create a sample ShowcaseUpdate record for testing'
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🧪 Testing Discord Embed Notification')
        )
        self.stdout.write('=' * 60)

        # Check environment variables first
        discord_token = os.getenv('DISCORD_TOKEN')
        channel_id = os.getenv('CHANNEL_ID')

        if not discord_token:
            self.stdout.write(
                self.style.ERROR('❌ DISCORD_TOKEN environment variable not set')
            )
            self.stdout.write('💡 Add to your .env file: DISCORD_TOKEN=your_bot_token')
            return

        if not channel_id:
            self.stdout.write(
                self.style.ERROR('❌ CHANNEL_ID environment variable not set')
            )
            self.stdout.write('💡 Add to your .env file: CHANNEL_ID=your_channel_id')
            return

        self.stdout.write(f'✅ Environment configured:')
        self.stdout.write(f'   DISCORD_TOKEN: Set (length: {len(discord_token)} chars)')
        self.stdout.write(f'   CHANNEL_ID: {channel_id}')
        self.stdout.write('')

        # Test connection if requested
        if options['test_connection']:
            self.stdout.write('🔗 Testing Discord connection...')
            try:
                discord_service = DiscordNotificationService()
                if discord_service.test_connection():
                    self.stdout.write(self.style.SUCCESS('✅ Discord connection successful!'))
                else:
                    self.stdout.write(self.style.ERROR('❌ Discord connection failed'))
                return
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'❌ Discord connection error: {e}'))
                return

        # Initialize Discord service
        try:
            discord_service = DiscordNotificationService()
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Failed to initialize Discord service: {e}'))
            return

        # Test connection first
        self.stdout.write('🔗 Testing Discord connection...')
        if not discord_service.test_connection():
            self.stdout.write(self.style.ERROR('❌ Discord connection failed'))
            return
        self.stdout.write('✅ Discord connection successful!')
        self.stdout.write('')

        # Find or create a ShowcaseUpdate record for testing
        showcase_update = None

        if options['use_existing']:
            # Try to find an existing ShowcaseUpdate record
            showcase_update = ShowcaseUpdate.objects.filter(
                replacement_status='COMPLETED'
            ).first()
            
            if showcase_update:
                self.stdout.write(f'📋 Using existing ShowcaseUpdate record: ID {showcase_update.id}')
            else:
                self.stdout.write('⚠️ No existing completed ShowcaseUpdate records found')

        if not showcase_update and options['create_sample']:
            # Create a sample ShowcaseUpdate record for testing
            self.stdout.write('🔨 Creating sample ShowcaseUpdate record...')
            
            showcase_update = ShowcaseUpdate.objects.create(
                creator='test_creator',
                discord_id='123456789012345678',  # Sample Discord ID
                product_id='test_product_123',
                product_name='Sample TikTok Product - Wireless Bluetooth Headphones',
                shop_name='TechStore Official',
                old_commission_rate=500,  # 5.00%
                new_commission_rate=1200,  # 12.00%
                old_commission_percentage=5.00,
                new_commission_percentage=12.00,
                commission_improvement=7.00,
                affiliate_link='https://affiliate.tiktokshop.com/connection/explore?product_id=test_product_123&creator_id=test_creator',
                main_image='https://p16-oec-va.ibyteimg.com/tos-maliva-i-o3syd03w52-us/sample-product-image.jpg',
                replacement_status='COMPLETED',
                replacement_completed_at=timezone.now(),
                created_at=timezone.now(),
                updated_at=timezone.now()
            )
            
            self.stdout.write(f'✅ Created sample ShowcaseUpdate record: ID {showcase_update.id}')

        if not showcase_update:
            self.stdout.write(self.style.WARNING('⚠️ No ShowcaseUpdate record available for testing'))
            self.stdout.write('💡 Use --create-sample to create a test record')
            self.stdout.write('💡 Or use --use-existing to find an existing record')
            return

        # Display the record details
        self.stdout.write('')
        self.stdout.write('📋 ShowcaseUpdate Record Details:')
        self.stdout.write(f'   ID: {showcase_update.id}')
        self.stdout.write(f'   Creator: {showcase_update.creator}')
        self.stdout.write(f'   Discord ID: {showcase_update.discord_id}')
        self.stdout.write(f'   Product: {showcase_update.product_name}')
        self.stdout.write(f'   Shop: {showcase_update.shop_name}')
        self.stdout.write(f'   Commission: {showcase_update.old_commission_percentage}% → {showcase_update.new_commission_percentage}% (+{showcase_update.commission_improvement}%)')
        self.stdout.write(f'   Affiliate Link: {showcase_update.affiliate_link[:50]}...')
        if showcase_update.main_image:
            self.stdout.write(f'   Main Image: {showcase_update.main_image[:50]}...')
        else:
            self.stdout.write('   Main Image: Not set')
        self.stdout.write('')

        # Send the Discord notification
        self.stdout.write('📤 Sending Discord notification...')
        
        try:
            success = discord_service.send_showcase_update_notification(showcase_update)
            
            if success:
                self.stdout.write(self.style.SUCCESS('✅ Discord notification sent successfully!'))
                self.stdout.write(f'🔗 Check your Discord channel: {channel_id}')
                self.stdout.write('')
                self.stdout.write('📋 The embed should include:')
                self.stdout.write('   🎉 Title with creator username')
                self.stdout.write('   📊 Commission improvement details')
                self.stdout.write('   🖼️ Product thumbnail (if main_image is set)')
                self.stdout.write('   🕐 Timestamp of the update')
                self.stdout.write('   🔗 Truncated affiliate link')
                self.stdout.write('   📝 Record ID in footer')
            else:
                self.stdout.write(self.style.ERROR('❌ Failed to send Discord notification'))
                self.stdout.write('💡 Check Discord bot permissions and channel access')
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Error sending Discord notification: {e}'))

        # Clean up sample record if created
        if options['create_sample'] and showcase_update:
            self.stdout.write('')
            self.stdout.write('🧹 Cleaning up sample record...')
            showcase_update.delete()
            self.stdout.write('✅ Sample record deleted')

        self.stdout.write('')
        self.stdout.write('📋 Next Steps:')
        self.stdout.write('   1. Check your Discord channel for the embed message')
        self.stdout.write('   2. Verify the embed formatting and content')
        self.stdout.write('   3. Test with real data using: python manage.py match_sample_products --days-back 1')
        self.stdout.write('   4. Set up automatic notifications in your cron jobs')
