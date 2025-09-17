from django.core.management.base import BaseCommand
from worker.sync_sample_applications import sync_all_showcase_products
from tiktok.services.showcase_products import ShowcaseProductService


class Command(BaseCommand):
    help = 'Sync showcase products for TikTok creators'

    def add_arguments(self, parser):
        parser.add_argument(
            '--discord-id',
            type=str,
            help='Discord ID of specific creator to sync (optional)',
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Sync showcase products for all creators',
        )
        parser.add_argument(
            '--clear-all',
            action='store_true',
            help='Clear all showcase products from database (use with caution)',
        )

    def handle(self, *args, **options):
        discord_id = options.get('discord_id')
        sync_all = options.get('all')
        clear_all = options.get('clear_all')

        if discord_id:
            self.stdout.write(f'Syncing showcase products for creator with Discord ID: {discord_id}')
            self.stdout.write(self.style.WARNING('This will REPLACE all existing showcase products with fresh data from TikTok API'))

            try:
                showcase_service = ShowcaseProductService()
                result = showcase_service.sync_showcase_products_for_creator(discord_id)

                if result.get('success'):
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'Successfully synced showcase products for creator:\n'
                            f'  - New products created: {result.get("saved_count", 0)}\n'
                            f'  - Old products removed: {result.get("removed_count", 0)}\n'
                            f'  - Total from API: {result.get("total_from_api", 0)} products\n'
                            f'  - Creator: {result.get("creator_username", discord_id)}\n'
                            f'  - Fields saved: product_id, discord_id, creator_id, commission_rate, collaboration_id'
                        )
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR(f'Failed to sync: {result.get("message", "Unknown error")}')
                    )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error syncing showcase products: {str(e)}')
                )
                
        elif sync_all:
            self.stdout.write('Syncing showcase products for all creators...')
            result = sync_all_showcase_products()
            
            if result.get('status') == 'completed':
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully completed showcase products sync:\n'
                        f'  - Total creators: {result.get("total_creators", 0)}\n'
                        f'  - Successfully processed: {result.get("creators_processed", 0)}\n'
                        f'  - Total products synced: {result.get("total_products", 0)}\n'
                        f'  - Success rate: {result.get("success_rate", "0%")}\n'
                        f'  - Failed creators: {len(result.get("failed_creators", []))}'
                    )
                )
                
                if result.get("failed_creators"):
                    self.stdout.write(
                        self.style.WARNING(f'Failed creators: {", ".join(result.get("failed_creators", []))}')
                    )
            else:
                self.stdout.write(
                    self.style.ERROR(f'Sync failed: {result.get("error", "Unknown error")}')
                )

        elif clear_all:
            self.stdout.write(self.style.WARNING('⚠️  CLEARING ALL SHOWCASE PRODUCTS FROM DATABASE'))
            self.stdout.write('This action cannot be undone!')

            from tiktok.models import ShowcaseProduct
            count = ShowcaseProduct.objects.count()

            if count == 0:
                self.stdout.write('No showcase products found to clear.')
            else:
                confirm = input(f'Are you sure you want to delete {count} showcase products? (yes/no): ')
                if confirm.lower() == 'yes':
                    ShowcaseProduct.objects.all().delete()
                    self.stdout.write(
                        self.style.SUCCESS(f'Successfully cleared {count} showcase products from database.')
                    )
                else:
                    self.stdout.write('Operation cancelled.')

        else:
            self.stdout.write(
                self.style.ERROR('Please specify either --discord-id <id>, --all, or --clear-all')
            )
