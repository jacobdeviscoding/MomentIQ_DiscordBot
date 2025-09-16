from django.core.management.base import BaseCommand
from tiktok.models import SampleApplication, TTCreator
from core.models import User


class Command(BaseCommand):
    help = 'Clear sample applications from database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--all',
            action='store_true',
            help='Clear ALL sample applications from database',
        )
        parser.add_argument(
            '--creator-id',
            type=str,
            help='Clear sample applications for specific creator (Discord ID)',
        )
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirm the deletion (required for safety)',
        )

    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(
                self.style.ERROR('❌ Please add --confirm flag to confirm deletion')
            )
            self.stdout.write('Usage examples:')
            self.stdout.write('  python manage.py clear_sample_apps --all --confirm')
            self.stdout.write('  python manage.py clear_sample_apps --creator-id 191847107866005504 --confirm')
            return

        if options['all']:
            # Clear all sample applications
            total_count = SampleApplication.objects.count()
            self.stdout.write(f"🗑️  Found {total_count} sample applications to delete")
            
            if total_count > 0:
                SampleApplication.objects.all().delete()
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Successfully deleted ALL {total_count} sample applications')
                )
            else:
                self.stdout.write('ℹ️  No sample applications found to delete')

        elif options['creator_id']:
            # Clear sample applications for specific creator
            discord_id = options['creator_id']
            
            try:
                user = User.objects.get(discord_id=discord_id)
                creator = TTCreator.objects.get(discord_id=user)
                
                creator_apps = SampleApplication.objects.filter(creator=creator)
                count = creator_apps.count()
                
                self.stdout.write(f"🗑️  Found {count} sample applications for creator {creator.username}")
                
                if count > 0:
                    creator_apps.delete()
                    self.stdout.write(
                        self.style.SUCCESS(f'✅ Successfully deleted {count} sample applications for creator {creator.username}')
                    )
                else:
                    self.stdout.write(f'ℹ️  No sample applications found for creator {creator.username}')
                    
            except User.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'❌ User with Discord ID {discord_id} not found')
                )
            except TTCreator.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'❌ TTCreator with Discord ID {discord_id} not found')
                )
        else:
            self.stdout.write(
                self.style.ERROR('❌ Please specify either --all or --creator-id')
            )

        # Show current state after deletion
        remaining_count = SampleApplication.objects.count()
        self.stdout.write(f"\n📊 Remaining sample applications in database: {remaining_count}")
        
        if remaining_count > 0:
            # Show breakdown by creator
            from django.db.models import Count
            creators_with_apps = (
                SampleApplication.objects
                .values('creator__username', 'creator__discord_id__discord_id')
                .annotate(app_count=Count('id'))
                .order_by('-app_count')
            )
            
            self.stdout.write("\n📋 Remaining applications by creator:")
            for creator_data in creators_with_apps:
                username = creator_data['creator__username']
                discord_id = creator_data['creator__discord_id__discord_id']
                app_count = creator_data['app_count']
                self.stdout.write(f"  - {username} (Discord: {discord_id}): {app_count} applications")

        self.stdout.write(
            self.style.SUCCESS('\n🎉 Clear operation completed!')
        )
