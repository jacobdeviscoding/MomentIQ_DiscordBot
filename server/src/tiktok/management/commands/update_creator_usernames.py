from django.core.management.base import BaseCommand
from tiktok.models import TTCreator
from integration.tiktok import CreatorAPI
from django.db import transaction
from django.db import models
from core.logger import logger


class Command(BaseCommand):
    help = 'Update TTCreator usernames by fetching from TikTok API using get_creator_profile'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be updated without making changes',
        )
        parser.add_argument(
            '--creator-id',
            type=str,
            help='Update specific creator by Discord ID',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Update all creators, even those with existing usernames',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        creator_id = options['creator_id']
        force_update = options['force']
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING('🔍 DRY RUN MODE - No changes will be made')
            )
        
        self.stdout.write(
            self.style.SUCCESS('🔄 Updating Creator Usernames from TikTok API')
        )

        # Initialize TikTok API
        creator_api = CreatorAPI()
        
        # Get creators to update
        if creator_id:
            creators = TTCreator.objects.select_related('discord_id').filter(
                discord_id__discord_id=creator_id
            )
            self.stdout.write(f"🎯 Targeting specific creator: {creator_id}")
        else:
            if force_update:
                creators = TTCreator.objects.select_related('discord_id').filter(
                    discord_id__isnull=False
                )
                self.stdout.write("🔄 Updating ALL creators (force mode)")
            else:
                creators = TTCreator.objects.select_related('discord_id').filter(
                    discord_id__isnull=False
                ).filter(
                    models.Q(username__isnull=True) | models.Q(username='') | models.Q(username='None')
                )
                self.stdout.write("🔄 Updating creators with missing/invalid usernames")
        
        total_creators = creators.count()
        self.stdout.write(f"📊 Found {total_creators} creators to process")
        
        if total_creators == 0:
            self.stdout.write("ℹ️  No creators found to update")
            return
        
        # Process each creator
        updated_count = 0
        failed_count = 0
        skipped_count = 0
        
        for i, creator in enumerate(creators, 1):
            try:
                discord_id = creator.discord_id.discord_id
                current_username = creator.username
                
                self.stdout.write(f"\n[{i}/{total_creators}] Processing Discord ID: {discord_id}")
                self.stdout.write(f"   Current username: '{current_username}'")
                
                # Fetch creator profile from TikTok API
                try:
                    profile_data = creator_api.get_creator_profile(discord_id=discord_id)
                    
                    if profile_data and profile_data.get('code') == 0:
                        data = profile_data.get('data', {})
                        api_username = data.get('username')
                        
                        if api_username:
                            self.stdout.write(f"   ✅ API returned username: '{api_username}'")
                            
                            # Check if update is needed
                            if current_username != api_username:
                                if not dry_run:
                                    with transaction.atomic():
                                        creator.username = api_username
                                        creator.save()
                                
                                self.stdout.write(f"   🔄 Updated: '{current_username}' -> '{api_username}'")
                                updated_count += 1
                            else:
                                self.stdout.write(f"   ✅ Username already correct, no update needed")
                                skipped_count += 1
                        else:
                            self.stdout.write(f"   ⚠️  API response missing username field")
                            failed_count += 1
                    else:
                        error_code = profile_data.get('code', 'unknown') if profile_data else 'no_response'
                        error_message = profile_data.get('message', 'Unknown error') if profile_data else 'No response'
                        self.stdout.write(f"   ❌ API error: Code {error_code} - {error_message}")
                        failed_count += 1
                
                except Exception as api_error:
                    self.stdout.write(f"   ❌ API call failed: {api_error}")
                    failed_count += 1
                    continue
                
            except Exception as e:
                self.stdout.write(f"   ❌ Error processing creator: {e}")
                failed_count += 1
                continue
        
        # Summary
        self.stdout.write(f"\n📊 SUMMARY:")
        self.stdout.write(f"   📈 Total processed: {total_creators}")
        self.stdout.write(f"   ✅ Updated: {updated_count}")
        self.stdout.write(f"   ⏭️  Skipped (already correct): {skipped_count}")
        self.stdout.write(f"   ❌ Failed: {failed_count}")
        
        if dry_run and updated_count > 0:
            self.stdout.write(f"\n💡 Run without --dry-run to apply {updated_count} updates")
        
        # Show updated creators
        if not dry_run and updated_count > 0:
            self.stdout.write(f"\n🎉 Successfully updated {updated_count} creator usernames!")
            
            # Show the updated creators
            updated_creators = TTCreator.objects.select_related('discord_id').filter(
                discord_id__discord_id__in=[c.discord_id.discord_id for c in creators]
            )
            
            self.stdout.write(f"\n👥 Updated Creators:")
            for creator in updated_creators:
                discord_id = creator.discord_id.discord_id
                self.stdout.write(f"   - {creator.username} (Discord ID: {discord_id})")

        self.stdout.write(
            self.style.SUCCESS('\n🎉 Username update completed!')
        )
