from django.core.management.base import BaseCommand
from tiktok.models import TTCreator
from core.models import User
from django.db.models import Count


class Command(BaseCommand):
    help = 'Debug TikTok creators data to find duplicates and issues'

    def add_arguments(self, parser):
        parser.add_argument(
            '--discord-id',
            type=str,
            help='Check specific Discord ID',
        )

    def handle(self, *args, **options):
        discord_id = options.get('discord_id')

        if discord_id:
            self.debug_specific_discord_id(discord_id)
            return
        self.stdout.write(
            self.style.SUCCESS('🔍 Debugging TikTok Creators Data')
        )

        # Check all TTCreator records
        creators = TTCreator.objects.select_related('discord_id').all()
        total_creators = creators.count()
        
        self.stdout.write(f"📊 Total TTCreator records: {total_creators}")
        
        if total_creators == 0:
            self.stdout.write("❌ No TTCreator records found!")
            return
        
        # Show all creator details
        self.stdout.write("\n👥 All TTCreator Records:")
        for i, creator in enumerate(creators, 1):
            try:
                discord_id = creator.discord_id.discord_id if creator.discord_id else "NO_USER"
                username = creator.username or "NO_USERNAME"
                user_email = creator.discord_id.email if creator.discord_id else "NO_EMAIL"
                
                self.stdout.write(f"  {i}. Creator: '{username}'")
                self.stdout.write(f"     Discord ID: {discord_id}")
                self.stdout.write(f"     User Email: {user_email}")
                self.stdout.write(f"     Created: {creator.created_at}")
                self.stdout.write("     ---")
                
            except Exception as e:
                self.stdout.write(f"  {i}. ❌ ERROR reading creator: {e}")
                self.stdout.write("     ---")
        
        # Check for duplicate Discord IDs
        self.stdout.write("\n🔍 Checking for Duplicate Discord IDs:")
        duplicate_discord_ids = (
            TTCreator.objects
            .values('discord_id__discord_id')
            .annotate(count=Count('id'))
            .filter(count__gt=1)
        )
        
        if duplicate_discord_ids:
            self.stdout.write("⚠️  Found duplicate Discord IDs:")
            for dup in duplicate_discord_ids:
                discord_id = dup['discord_id__discord_id']
                count = dup['count']
                self.stdout.write(f"   Discord ID {discord_id}: {count} creators")
                
                # Show the duplicate creators
                dup_creators = TTCreator.objects.filter(discord_id__discord_id=discord_id)
                for creator in dup_creators:
                    self.stdout.write(f"     - Creator ID {creator.id}: '{creator.username}' (created: {creator.created_at})")
        else:
            self.stdout.write("✅ No duplicate Discord IDs found")
        
        # Check for creators with missing User records
        self.stdout.write("\n🔍 Checking for Missing User Records:")
        creators_without_users = TTCreator.objects.filter(discord_id__isnull=True)
        if creators_without_users.exists():
            self.stdout.write(f"⚠️  Found {creators_without_users.count()} creators without User records:")
            for creator in creators_without_users:
                self.stdout.write(f"   Creator ID {creator.id}: '{creator.username}'")
        else:
            self.stdout.write("✅ All creators have User records")
        
        # Check for creators with empty usernames
        self.stdout.write("\n🔍 Checking for Empty Usernames:")
        creators_no_username = TTCreator.objects.filter(username__isnull=True) | TTCreator.objects.filter(username='')
        if creators_no_username.exists():
            self.stdout.write(f"⚠️  Found {creators_no_username.count()} creators with empty usernames:")
            for creator in creators_no_username:
                discord_id = creator.discord_id.discord_id if creator.discord_id else "NO_USER"
                self.stdout.write(f"   Creator ID {creator.id}: Discord ID {discord_id}")
        else:
            self.stdout.write("✅ All creators have usernames")
        
        # Show unique Discord IDs that would be processed
        self.stdout.write("\n📋 Unique Discord IDs that would be processed:")
        unique_discord_ids = set()
        for creator in creators:
            if creator.discord_id:
                unique_discord_ids.add(creator.discord_id.discord_id)
        
        self.stdout.write(f"   Unique Discord IDs: {len(unique_discord_ids)}")
        for discord_id in sorted(unique_discord_ids):
            self.stdout.write(f"   - {discord_id}")
        
        # Recommendations
        self.stdout.write(f"\n💡 RECOMMENDATIONS:")
        if len(unique_discord_ids) < total_creators:
            self.stdout.write("   ⚠️  You have duplicate creators for the same Discord IDs")
            self.stdout.write("   🔧 Consider removing duplicate TTCreator records")
        
        if creators_without_users.exists():
            self.stdout.write("   ⚠️  Some creators don't have User records")
            self.stdout.write("   🔧 Consider cleaning up orphaned TTCreator records")
        
        if creators_no_username.exists():
            self.stdout.write("   ⚠️  Some creators have empty usernames")
            self.stdout.write("   🔧 Consider updating usernames or removing invalid records")

        self.stdout.write(
            self.style.SUCCESS('\n🎉 Debug completed!')
        )

    def debug_specific_discord_id(self, discord_id):
        """Debug a specific Discord ID."""
        self.stdout.write(f'\n🔍 Debugging Discord ID: {discord_id}')
        self.stdout.write('=' * 60)

        # Check if User exists
        try:
            user = User.objects.get(discord_id=discord_id)
            self.stdout.write(f'✅ User found: ID={user.id}, Discord ID={user.discord_id}')
        except User.DoesNotExist:
            self.stdout.write(f'❌ No User found with Discord ID: {discord_id}')
            user = None

        # Check if TTCreator exists (direct lookup)
        try:
            creator_direct = TTCreator.objects.get(discord_id=discord_id)
            self.stdout.write(f'✅ TTCreator found (direct): {creator_direct.username}')
        except TTCreator.DoesNotExist:
            self.stdout.write(f'❌ No TTCreator found with direct Discord ID lookup')

        # Check if TTCreator exists (via User)
        if user:
            try:
                creator_via_user = TTCreator.objects.get(discord_id=user)
                self.stdout.write(f'✅ TTCreator found (via User): {creator_via_user.username}')
            except TTCreator.DoesNotExist:
                self.stdout.write(f'❌ No TTCreator found linked to User')

        # Show similar Discord IDs
        self.stdout.write(f'\n🔍 Similar Discord IDs in database:')
        similar_users = User.objects.filter(discord_id__icontains=discord_id[-6:])[:5]
        for u in similar_users:
            self.stdout.write(f'   - User ID={u.id}, Discord ID={u.discord_id}')

        # Show all creators for reference
        self.stdout.write(f'\n📋 All available creators:')
        all_creators = TTCreator.objects.select_related('discord_id').all()[:10]
        for creator in all_creators:
            discord_id_str = creator.discord_id.discord_id if creator.discord_id else 'None'
            self.stdout.write(f'   - Creator: {creator.username}, Discord ID: {discord_id_str}')
