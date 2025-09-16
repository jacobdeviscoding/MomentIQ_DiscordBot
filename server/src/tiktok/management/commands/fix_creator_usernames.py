from django.core.management.base import BaseCommand
from tiktok.models import TTCreator
from core.models import User
from django.db import transaction


class Command(BaseCommand):
    help = 'Fix TTCreator records with None usernames and clean up duplicates'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be done without making changes',
        )
        parser.add_argument(
            '--fix-usernames',
            action='store_true',
            help='Fix None usernames by using User email or Discord ID',
        )
        parser.add_argument(
            '--remove-duplicates',
            action='store_true',
            help='Remove duplicate TTCreator records (keeps the oldest)',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        fix_usernames = options['fix_usernames']
        remove_duplicates = options['remove_duplicates']
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING('🔍 DRY RUN MODE - No changes will be made')
            )
        
        self.stdout.write(
            self.style.SUCCESS('🔧 Fixing TTCreator Data Issues')
        )

        # Get all creators
        creators = TTCreator.objects.select_related('discord_id').all()
        total_creators = creators.count()
        
        self.stdout.write(f"📊 Total TTCreator records: {total_creators}")
        
        # Find creators with None usernames
        none_username_creators = TTCreator.objects.filter(username__isnull=True) | TTCreator.objects.filter(username='')
        none_count = none_username_creators.count()
        
        self.stdout.write(f"⚠️  Creators with None/empty usernames: {none_count}")
        
        if fix_usernames and none_count > 0:
            self.stdout.write("\n🔧 Fixing None usernames...")
            fixed_count = 0
            
            with transaction.atomic():
                for creator in none_username_creators:
                    try:
                        if creator.discord_id:
                            # Try to use email username part
                            email = creator.discord_id.email
                            if email and '@' in email:
                                new_username = email.split('@')[0]
                            else:
                                # Fallback to Discord ID
                                new_username = f"user_{creator.discord_id.discord_id}"
                            
                            if not dry_run:
                                creator.username = new_username
                                creator.save()
                            
                            self.stdout.write(f"   ✅ Fixed Creator ID {creator.id}: '{creator.username}' -> '{new_username}'")
                            fixed_count += 1
                        else:
                            self.stdout.write(f"   ❌ Creator ID {creator.id}: No User record, cannot fix")
                    
                    except Exception as e:
                        self.stdout.write(f"   ❌ Error fixing Creator ID {creator.id}: {e}")
            
            if not dry_run:
                self.stdout.write(f"✅ Fixed {fixed_count} creator usernames")
            else:
                self.stdout.write(f"📋 Would fix {fixed_count} creator usernames")
        
        # Find duplicate Discord IDs
        from django.db.models import Count
        duplicate_discord_ids = (
            TTCreator.objects
            .values('discord_id__discord_id')
            .annotate(count=Count('id'))
            .filter(count__gt=1)
        )
        
        duplicate_count = duplicate_discord_ids.count()
        self.stdout.write(f"\n⚠️  Discord IDs with multiple creators: {duplicate_count}")
        
        if remove_duplicates and duplicate_count > 0:
            self.stdout.write("\n🗑️  Removing duplicate creators...")
            removed_count = 0
            
            with transaction.atomic():
                for dup in duplicate_discord_ids:
                    discord_id = dup['discord_id__discord_id']
                    dup_creators = TTCreator.objects.filter(discord_id__discord_id=discord_id).order_by('created_at')
                    
                    # Keep the first (oldest) creator, remove the rest
                    keep_creator = dup_creators.first()
                    remove_creators = dup_creators[1:]
                    
                    self.stdout.write(f"   Discord ID {discord_id}:")
                    self.stdout.write(f"     ✅ Keeping: Creator ID {keep_creator.id} ('{keep_creator.username}', created: {keep_creator.created_at})")
                    
                    for creator in remove_creators:
                        if not dry_run:
                            creator.delete()
                        self.stdout.write(f"     🗑️  Removing: Creator ID {creator.id} ('{creator.username}', created: {creator.created_at})")
                        removed_count += 1
            
            if not dry_run:
                self.stdout.write(f"✅ Removed {removed_count} duplicate creators")
            else:
                self.stdout.write(f"📋 Would remove {removed_count} duplicate creators")
        
        # Show final summary
        self.stdout.write(f"\n📊 SUMMARY:")
        if not dry_run:
            final_creators = TTCreator.objects.count()
            final_none_usernames = (TTCreator.objects.filter(username__isnull=True) | TTCreator.objects.filter(username='')).count()
            final_duplicates = (
                TTCreator.objects
                .values('discord_id__discord_id')
                .annotate(count=Count('id'))
                .filter(count__gt=1)
                .count()
            )
            
            self.stdout.write(f"   📈 Total creators: {final_creators}")
            self.stdout.write(f"   ❌ None usernames: {final_none_usernames}")
            self.stdout.write(f"   🔄 Duplicate Discord IDs: {final_duplicates}")
        
        if dry_run:
            self.stdout.write("   🔍 Run without --dry-run to apply changes")
        
        self.stdout.write(
            self.style.SUCCESS('\n🎉 Creator data fix completed!')
        )
