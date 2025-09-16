from django.core.management.base import BaseCommand
from django.core.management import call_command


class Command(BaseCommand):
    help = 'Debug and cleanup TTCreator data issues in one command'

    def add_arguments(self, parser):
        parser.add_argument(
            '--fix',
            action='store_true',
            help='Apply fixes after debugging (otherwise just shows issues)',
        )

    def handle(self, *args, **options):
        fix_issues = options['fix']
        
        self.stdout.write(
            self.style.SUCCESS('🔍 STEP 1: Debugging Creator Data Issues')
        )
        
        # Run debug command
        call_command('debug_creators')
        
        if fix_issues:
            self.stdout.write(
                self.style.SUCCESS('\n🔧 STEP 2: Applying Fixes')
            )

            # Remove duplicates first
            self.stdout.write("\n🗑️  Removing duplicate creators...")
            call_command('fix_creator_usernames', '--remove-duplicates')

            # Update usernames from TikTok API
            self.stdout.write("\n🔄 Updating usernames from TikTok API...")
            call_command('update_creator_usernames')

            # Fix any remaining None usernames as fallback
            self.stdout.write("\n📝 Fixing any remaining None usernames...")
            call_command('fix_creator_usernames', '--fix-usernames')

            self.stdout.write(
                self.style.SUCCESS('\n✅ STEP 3: Verification - Running Debug Again')
            )

            # Run debug again to verify
            call_command('debug_creators')

        else:
            self.stdout.write(
                self.style.WARNING('\n💡 To apply fixes, run: python manage.py cleanup_creators --fix')
            )

        self.stdout.write(
            self.style.SUCCESS('\n🎉 Cleanup completed!')
        )
