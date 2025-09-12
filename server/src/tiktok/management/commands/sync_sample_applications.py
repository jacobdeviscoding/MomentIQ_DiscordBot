from django.core.management.base import BaseCommand
from worker.sync_sample_applications import sync_all_sample_applications, sync_creator_sample_applications


class Command(BaseCommand):
    help = 'Sync sample applications for TikTok creators'

    def add_arguments(self, parser):
        parser.add_argument(
            '--discord-id',
            type=str,
            help='Discord ID of specific creator to sync (optional)',
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Sync sample applications for all creators',
        )

    def handle(self, *args, **options):
        discord_id = options.get('discord_id')
        sync_all = options.get('all')

        if discord_id:
            self.stdout.write(f'Syncing sample applications for creator with Discord ID: {discord_id}')
            result = sync_creator_sample_applications(discord_id)
            
            if result.get('status') == 'success':
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully synced {result.get("applications_synced", 0)} '
                        f'sample applications for creator {result.get("creator", discord_id)}'
                    )
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f'Failed to sync: {result.get("error", "Unknown error")}')
                )
                
        elif sync_all:
            self.stdout.write('Syncing sample applications for all creators...')
            result = sync_all_sample_applications()
            
            if result.get('status') == 'completed':
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully processed {result.get("creators_processed", 0)}/{result.get("total_creators", 0)} creators. '
                        f'Total applications synced: {result.get("total_applications", 0)}. '
                        f'Success rate: {result.get("success_rate", "0%")}'
                    )
                )
                
                failed_creators = result.get('failed_creators', [])
                if failed_creators:
                    self.stdout.write(
                        self.style.WARNING(f'Failed to sync {len(failed_creators)} creators:')
                    )
                    for failed in failed_creators:
                        self.stdout.write(f'  - {failed.get("username", "Unknown")} ({failed.get("discord_id", "Unknown")}): {failed.get("error", "Unknown error")}')
            else:
                self.stdout.write(
                    self.style.ERROR('Failed to complete sync operation')
                )
        else:
            self.stdout.write(
                self.style.ERROR('Please specify either --discord-id <ID> or --all')
            )
