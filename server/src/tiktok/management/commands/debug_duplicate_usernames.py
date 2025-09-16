from django.core.management.base import BaseCommand
from tiktok.models import TTCreator, SampleApplication
from core.models import User
from django.db.models import Count
from integration.tiktok import CreatorAPI


class Command(BaseCommand):
    help = 'Debug creators with same username but different Discord IDs'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            default='jessiaca6942',
            help='Username to investigate (default: jessiaca6942)',
        )
        parser.add_argument(
            '--check-api',
            action='store_true',
            help='Check what TikTok API returns for each Discord ID',
        )

    def handle(self, *args, **options):
        username = options['username']
        check_api = options['check_api']
        
        self.stdout.write(
            self.style.SUCCESS(f'🔍 Investigating Username: {username}')
        )

        # Find all creators with this username
        creators = TTCreator.objects.select_related('discord_id').filter(username=username)
        total_creators = creators.count()
        
        self.stdout.write(f"📊 Found {total_creators} creators with username '{username}'")
        
        if total_creators == 0:
            self.stdout.write("❌ No creators found with this username")
            return
        
        # Show detailed info for each creator
        self.stdout.write(f"\n👥 Creator Details:")
        discord_ids = []
        
        for i, creator in enumerate(creators, 1):
            discord_id = creator.discord_id.discord_id if creator.discord_id else "NO_USER"
            user_email = creator.discord_id.email if creator.discord_id else "NO_EMAIL"
            
            # Count sample applications for this creator
            sample_count = SampleApplication.objects.filter(creator=creator).count()
            
            self.stdout.write(f"  {i}. Creator ID: {creator.id}")
            self.stdout.write(f"     Username: {creator.username}")
            self.stdout.write(f"     Discord ID: {discord_id}")
            self.stdout.write(f"     User Email: {user_email}")
            self.stdout.write(f"     Created: {creator.created_at}")
            self.stdout.write(f"     Sample Apps: {sample_count}")
            self.stdout.write(f"     Creator User ID: {creator.creator_user_id}")
            self.stdout.write("     ---")
            
            if discord_id != "NO_USER":
                discord_ids.append(discord_id)
        
        # Check if sample applications are duplicated
        self.stdout.write(f"\n🔍 Sample Application Analysis:")
        
        # Get all sample application IDs for these creators
        all_sample_app_ids = set()
        creator_sample_apps = {}
        
        for creator in creators:
            sample_apps = SampleApplication.objects.filter(creator=creator).values_list('sample_application_id', flat=True)
            sample_app_list = list(sample_apps)
            creator_sample_apps[creator.id] = sample_app_list
            all_sample_app_ids.update(sample_app_list)
        
        self.stdout.write(f"   📊 Total unique sample application IDs: {len(all_sample_app_ids)}")
        
        # Check for overlaps
        if len(creators) > 1:
            creator_ids = list(creator_sample_apps.keys())
            for i, creator_id_1 in enumerate(creator_ids):
                for creator_id_2 in creator_ids[i+1:]:
                    set1 = set(creator_sample_apps[creator_id_1])
                    set2 = set(creator_sample_apps[creator_id_2])
                    overlap = set1.intersection(set2)
                    
                    if overlap:
                        self.stdout.write(f"   ⚠️  Creator {creator_id_1} and {creator_id_2} share {len(overlap)} sample applications!")
                        self.stdout.write(f"      Shared IDs: {list(overlap)[:5]}{'...' if len(overlap) > 5 else ''}")
                    else:
                        self.stdout.write(f"   ✅ Creator {creator_id_1} and {creator_id_2} have no overlapping sample applications")
        
        # Check TikTok API responses if requested
        if check_api and discord_ids:
            self.stdout.write(f"\n🔍 TikTok API Investigation:")
            creator_api = CreatorAPI()

            api_results = {}

            for discord_id in discord_ids:
                try:
                    self.stdout.write(f"\n   📞 Calling API for Discord ID: {discord_id}")

                    # Get creator profile
                    profile_data = creator_api.get_creator_profile(discord_id=discord_id)

                    if profile_data and profile_data.get('code') == 0:
                        data = profile_data.get('data', {})
                        api_username = data.get('username')
                        creator_user_open_id = data.get('creator_user_open_id')

                        self.stdout.write(f"      ✅ API Username: {api_username}")
                        self.stdout.write(f"      🆔 Creator Open ID: {creator_user_open_id}")

                        # Also check sample applications count
                        try:
                            sample_apps_data = creator_api.search_sample_applications(
                                discord_id=discord_id,
                                application_statuses=["PENDING", "AWAITING_SHIPMENT"]
                            )
                            sample_count = len(sample_apps_data.get('sample_applications', []))
                            self.stdout.write(f"      📦 Sample Applications: {sample_count}")
                        except Exception as sample_error:
                            self.stdout.write(f"      ❌ Sample Apps Error: {sample_error}")
                            sample_count = "ERROR"

                        api_results[discord_id] = {
                            'username': api_username,
                            'creator_user_open_id': creator_user_open_id,
                            'sample_count': sample_count
                        }
                    else:
                        error_msg = profile_data.get('message', 'Unknown error') if profile_data else 'No response'
                        self.stdout.write(f"      ❌ API Error: {error_msg}")
                        api_results[discord_id] = {'error': error_msg}

                except Exception as e:
                    self.stdout.write(f"      ❌ Exception: {e}")
                    api_results[discord_id] = {'error': str(e)}
            
            # Analyze API results
            self.stdout.write(f"\n📊 API Results Analysis:")

            unique_usernames = set()
            unique_open_ids = set()
            sample_counts = {}

            for discord_id, result in api_results.items():
                if 'username' in result:
                    unique_usernames.add(result['username'])
                if 'creator_user_open_id' in result:
                    unique_open_ids.add(result['creator_user_open_id'])
                if 'sample_count' in result:
                    sample_counts[discord_id] = result['sample_count']

            self.stdout.write(f"   📈 Unique API usernames: {len(unique_usernames)} - {list(unique_usernames)}")
            self.stdout.write(f"   🆔 Unique creator open IDs: {len(unique_open_ids)} - {list(unique_open_ids)}")
            self.stdout.write(f"   📦 Sample application counts by Discord ID:")
            for discord_id, count in sample_counts.items():
                self.stdout.write(f"      - {discord_id}: {count} sample applications")

            if len(unique_usernames) == 1 and len(unique_open_ids) == 1:
                self.stdout.write("   ⚠️  ISSUE: All Discord IDs map to the SAME TikTok creator!")
                self.stdout.write("   💡 This means multiple Discord users are linked to one TikTok account")
            elif len(unique_usernames) > 1 or len(unique_open_ids) > 1:
                self.stdout.write("   ✅ Different Discord IDs map to different TikTok creators")
                self.stdout.write("   💡 Database usernames should be updated to reflect actual TikTok usernames")
        
        # Recommendations
        self.stdout.write(f"\n💡 RECOMMENDATIONS:")
        
        if total_creators > 1:
            self.stdout.write("   ⚠️  Multiple creators with same username detected")
            
            if check_api and len(set(result.get('creator_user_open_id') for result in api_results.values() if 'creator_user_open_id' in result)) == 1:
                self.stdout.write("   🔧 SOLUTION: Remove duplicate TTCreator records - they all point to same TikTok account")
                self.stdout.write("   📝 Keep the oldest creator record and delete the others")
            else:
                self.stdout.write("   🔧 SOLUTION: Update usernames to be unique or investigate data corruption")
        
        self.stdout.write(
            self.style.SUCCESS('\n🎉 Investigation completed!')
        )
