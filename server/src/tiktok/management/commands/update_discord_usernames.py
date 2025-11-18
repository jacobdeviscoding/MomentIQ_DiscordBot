"""
Django management command to update Discord usernames for all TTCreator records.
"""
from django.core.management.base import BaseCommand
from tiktok.services.discord_username import DiscordUsernameService
from tiktok.models import TTCreator


class Command(BaseCommand):
    help = 'Update Discord usernames for all TTCreator records'

    def add_arguments(self, parser):
        parser.add_argument(
            '--discord-id',
            type=str,
            help='Update Discord username for a specific Discord ID only'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be updated without making changes'
        )

    def handle(self, *args, **options):
        discord_service = DiscordUsernameService()
        
        if options['discord_id']:
            # Update specific creator by Discord ID
            self.update_single_creator(discord_service, options['discord_id'], options['dry_run'])
        else:
            # Update all creators
            self.update_all_creators(discord_service, options['dry_run'])

    def update_single_creator(self, discord_service, discord_id, dry_run):
        """Update Discord username for a single creator."""
        self.stdout.write(f"Updating Discord username for Discord ID: {discord_id}")
        
        try:
            creator = TTCreator.objects.select_related('discord_id').get(
                discord_id__discord_id=discord_id
            )
            
            if dry_run:
                current_username = creator.discord_username or "None"
                new_username = discord_service.get_discord_username(discord_id)
                self.stdout.write(
                    f"[DRY RUN] Creator {creator.id}: {current_username} -> {new_username}"
                )
            else:
                success = discord_service.update_creator_discord_username(creator)
                if success:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f"✅ Updated Discord username for creator {creator.id}: {creator.discord_username}"
                        )
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING(
                            f"⚠️ No update needed for creator {creator.id}: {creator.discord_username}"
                        )
                    )
                    
        except TTCreator.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f"❌ No creator found with Discord ID: {discord_id}")
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ Error updating creator: {e}")
            )

    def update_all_creators(self, discord_service, dry_run):
        """Update Discord usernames for all creators."""
        self.stdout.write("Updating Discord usernames for all creators...")
        
        creators = TTCreator.objects.select_related('discord_id').all()
        total_creators = creators.count()
        
        if total_creators == 0:
            self.stdout.write(self.style.WARNING("No creators found in database"))
            return
        
        self.stdout.write(f"Found {total_creators} creators to process")
        
        if dry_run:
            self.stdout.write(self.style.WARNING("[DRY RUN MODE] - No changes will be made"))
            
            for creator in creators:
                if creator.discord_id and creator.discord_id.discord_id:
                    current_username = creator.discord_username or "None"
                    new_username = discord_service.get_discord_username(creator.discord_id.discord_id)
                    self.stdout.write(
                        f"[DRY RUN] Creator {creator.id}: {current_username} -> {new_username}"
                    )
                else:
                    self.stdout.write(
                        f"[DRY RUN] Creator {creator.id}: No Discord ID - skipping"
                    )
        else:
            results = discord_service.update_all_creators_discord_usernames()
            
            self.stdout.write("\n" + "="*50)
            self.stdout.write("DISCORD USERNAME UPDATE RESULTS")
            self.stdout.write("="*50)
            self.stdout.write(f"Total creators: {results['total_creators']}")
            self.stdout.write(
                self.style.SUCCESS(f"✅ Updated: {results['updated_count']}")
            )
            self.stdout.write(
                self.style.WARNING(f"⚠️ Skipped: {results['skipped_count']}")
            )
            self.stdout.write(
                self.style.ERROR(f"❌ Errors: {results['error_count']}")
            )
            
            if results['updated_count'] > 0:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"\n🎉 Successfully updated Discord usernames for {results['updated_count']} creators!"
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        "\n⚠️ No Discord usernames were updated. All creators may already have current usernames."
                    )
                )
