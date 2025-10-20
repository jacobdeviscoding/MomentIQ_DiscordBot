from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from core.logger import logger
from tiktok.services.sample_product_matching import SampleProductMatchingService


class Command(BaseCommand):
    help = """
    Match sample applications with campaign products.

    This command finds matches between sample product IDs from sample applications
    and product IDs from campaign products, then creates SampleProductMatch records.

    By default, only processes sample applications detected in the last 24 hours.
    Use --all-historical to process ALL historical sample applications.

    Usage:
        python manage.py match_sample_products                    # Last 24 hours only
        python manage.py match_sample_products --all-historical   # ALL historical data
        python manage.py match_sample_products --days-back 7      # Last 7 days
        python manage.py match_sample_products --verbose --limit 100
        python manage.py match_sample_products --dry-run --all-historical
    """

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be matched without actually creating matches',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output with detailed progress',
        )
        parser.add_argument(
            '--limit',
            type=int,
            help='Limit the number of sample applications to process',
        )
        parser.add_argument(
            '--all-historical',
            action='store_true',
            help='Process ALL historical sample applications (not just last 24 hours)',
        )
        parser.add_argument(
            '--days-back',
            type=int,
            help='Process sample applications from the last N days (e.g., --days-back 7)',
        )
        parser.add_argument(
            '--cleanup-old',
            type=int,
            help='Clean up matches older than specified days (e.g., --cleanup-old 30)',
        )

    def handle(self, *args, **options):
        start_time = timezone.now()

        # Determine processing scope
        if options['all_historical']:
            scope_description = "ALL HISTORICAL sample applications"
        elif options['days_back']:
            scope_description = f"sample applications from last {options['days_back']} days"
        else:
            scope_description = "sample applications from last 24 hours (default)"

        self.stdout.write(
            self.style.SUCCESS(
                f"🔍 Starting sample product matching at {start_time.strftime('%Y-%m-%d %H:%M:%S')}"
            )
        )
        self.stdout.write(f"📅 Scope: {scope_description}")

        if options['dry_run']:
            self.stdout.write(
                self.style.WARNING("🔍 DRY RUN MODE - No matches will be created")
            )

        if options['verbose']:
            self.stdout.write("📋 Verbose mode enabled")

        if options['limit']:
            self.stdout.write(f"📊 Limited to {options['limit']} sample applications")

        # Validate conflicting options
        if options['all_historical'] and options['days_back']:
            self.stdout.write(
                self.style.ERROR("❌ Cannot use both --all-historical and --days-back options together")
            )
            return
        
        try:
            # Initialize the service
            service = SampleProductMatchingService()
            
            # Handle cleanup if requested
            if options['cleanup_old']:
                self.stdout.write(f"🧹 Cleaning up matches older than {options['cleanup_old']} days...")
                cleaned_count = service.cleanup_old_matches(options['cleanup_old'])
                self.stdout.write(
                    self.style.SUCCESS(f"✅ Cleaned up {cleaned_count} old matches")
                )
            
            if options['dry_run']:
                # For dry run, show what would be processed
                from tiktok.models import NewSampleApplication, CampaignProduct
                from datetime import timedelta

                # Apply the same filtering logic as the actual processing
                if options['all_historical']:
                    sample_apps_query = NewSampleApplication.objects.all().order_by('-detected_at')
                elif options['days_back']:
                    cutoff_date = timezone.now() - timedelta(days=options['days_back'])
                    sample_apps_query = NewSampleApplication.objects.filter(
                        detected_at__gte=cutoff_date
                    ).order_by('-detected_at')
                else:
                    # Default: last 24 hours
                    last_day = timezone.now() - timedelta(days=1)
                    sample_apps_query = NewSampleApplication.objects.filter(
                        detected_at__gte=last_day
                    ).order_by('-detected_at')

                if options['limit']:
                    sample_apps_query = sample_apps_query[:options['limit']]

                sample_apps = list(sample_apps_query)
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f"📊 Would process {len(sample_apps)} sample applications:"
                    )
                )
                
                potential_matches = 0
                for i, sample_app in enumerate(sample_apps[:10], 1):  # Show first 10
                    matching_products = CampaignProduct.objects.filter(
                        product_id=sample_app.sample_product_id
                    ).count()
                    
                    self.stdout.write(
                        f"  {i}. {sample_app.creator} - {sample_app.sample_product_id} "
                        f"({matching_products} potential matches)"
                    )
                    potential_matches += matching_products
                
                if len(sample_apps) > 10:
                    self.stdout.write(f"  ... and {len(sample_apps) - 10} more")
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f"📊 Total potential matches: {potential_matches}"
                    )
                )
                self.stdout.write(
                    self.style.SUCCESS("✅ Dry run completed - no matches were created")
                )
                return
            
            # Perform the actual matching
            if options['verbose']:
                self.stdout.write("🔍 Starting sample product matching...")

            # Choose the appropriate matching method based on options
            if options['all_historical']:
                result = service.match_all_sample_applications(limit=options['limit'])
            elif options['days_back']:
                result = service.match_all_sample_applications(
                    limit=options['limit'],
                    days_back=options['days_back']
                )
            else:
                # Default: last 24 hours only
                result = service.match_new_sample_applications(limit=options['limit'])
            
            # Display results
            end_time = timezone.now()
            duration = end_time - start_time
            
            self.stdout.write("\n" + "="*60)
            self.stdout.write(
                self.style.SUCCESS("🎉 SAMPLE PRODUCT MATCHING COMPLETED")
            )
            self.stdout.write("="*60)
            
            # Summary statistics
            self.stdout.write(f"⏱️  Duration: {duration}")
            self.stdout.write(f"📅 Processing scope: {result.get('scope', 'unknown')}")
            self.stdout.write(f"📊 Sample applications processed: {result['total_sample_apps']}")
            self.stdout.write(f"🔍 Matches found: {result['matches_found']}")
            self.stdout.write(f"✅ New matches created: {result['matches_created']}")
            self.stdout.write(f"🔄 Existing matches updated: {result['matches_updated']}")
            self.stdout.write(f"❌ No matches found: {result['no_matches']}")
            
            # Calculate success rate
            if result['total_sample_apps'] > 0:
                success_rate = (result['matches_found'] / result['total_sample_apps']) * 100
                self.stdout.write(f"📈 Match rate: {success_rate:.1f}%")
            
            # Show errors if any
            if result['errors']:
                self.stdout.write(
                    self.style.ERROR(f"\n⚠️  {len(result['errors'])} errors occurred:")
                )
                for error in result['errors'][:5]:  # Show first 5 errors
                    self.stdout.write(f"   • {error}")
                if len(result['errors']) > 5:
                    self.stdout.write(f"   ... and {len(result['errors']) - 5} more errors")
            
            # Show overall statistics
            stats = service.get_matching_statistics()
            self.stdout.write(f"\n📊 Overall Match Statistics:")
            self.stdout.write(f"   • Total matches in database: {stats['total_matches']}")
            self.stdout.write(f"   • Active matches: {stats['active_matches']}")
            self.stdout.write(f"   • Approved product matches: {stats['approved_matches']}")
            self.stdout.write(f"   • Available product matches: {stats['available_matches']}")
            self.stdout.write(f"   • Unique creators: {stats['unique_creators']}")
            self.stdout.write(f"   • Unique campaigns: {stats['unique_campaigns']}")
            self.stdout.write(f"   • Unique shops: {stats['unique_shops']}")
            
            # Final status
            if result['matches_found'] > 0:
                self.stdout.write(
                    self.style.SUCCESS(f"\n🎯 Successfully processed {result['matches_found']} matches!")
                )
            else:
                self.stdout.write(
                    self.style.WARNING("\n⚠️  No matches found - check if sample applications and campaign products are synced")
                )
            
            # Recommendations
            self.stdout.write("\n📋 Next Steps:")
            self.stdout.write("   • Check Django admin: /admin/ → TikTok → Sample product matches")
            self.stdout.write("   • Review matches for your creators")
            if result['errors']:
                self.stdout.write("   • Investigate and resolve the errors shown above")
            self.stdout.write("   • Set up daily automation after sample applications sync")
            self.stdout.write("   • Use matches for creator notifications and commission tracking")
            
        except Exception as e:
            logger.error(f"❌ Sample product matching command failed: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            
            self.stdout.write(
                self.style.ERROR(f"❌ Matching failed with error: {str(e)}")
            )
            raise CommandError(f"Sample product matching failed: {str(e)}")
        
        finally:
            end_time = timezone.now()
            duration = end_time - start_time
            self.stdout.write(
                self.style.SUCCESS(
                    f"\n🏁 Command completed at {end_time.strftime('%Y-%m-%d %H:%M:%S')} (took {duration})"
                )
            )
