from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from core.logger import logger
from tiktok.services.affiliate_links import AffiliateLinkService


class Command(BaseCommand):
    help = """
    Generate affiliate links for matches with better campaign commission rates.
    
    This command finds sample product matches where the campaign commission rate
    is higher than the sample commission rate, and generates affiliate links
    using the higher commission rate for better earnings.
    
    Usage:
        python manage.py generate_affiliate_links
        python manage.py generate_affiliate_links --verbose
        python manage.py generate_affiliate_links --dry-run
        python manage.py generate_affiliate_links --limit 10
    """

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what links would be generated without actually generating them',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output with detailed progress',
        )
        parser.add_argument(
            '--limit',
            type=int,
            help='Limit the number of matches to process',
        )
        parser.add_argument(
            '--cleanup-old',
            type=int,
            help='Clean up affiliate links older than specified days (e.g., --cleanup-old 90)',
        )

    def handle(self, *args, **options):
        start_time = timezone.now()
        
        self.stdout.write(
            self.style.SUCCESS(
                f"🔗 Starting affiliate link generation at {start_time.strftime('%Y-%m-%d %H:%M:%S')}"
            )
        )
        
        if options['dry_run']:
            self.stdout.write(
                self.style.WARNING("🔍 DRY RUN MODE - No links will be generated")
            )
        
        if options['verbose']:
            self.stdout.write("📋 Verbose mode enabled")
        
        if options['limit']:
            self.stdout.write(f"📊 Limited to {options['limit']} matches")
        
        try:
            # Initialize the service
            service = AffiliateLinkService()
            
            # Handle cleanup if requested
            if options['cleanup_old']:
                self.stdout.write(f"🧹 Cleaning up affiliate links older than {options['cleanup_old']} days...")
                cleaned_count = service.cleanup_old_links(options['cleanup_old'])
                self.stdout.write(
                    self.style.SUCCESS(f"✅ Cleaned up {cleaned_count} old affiliate links")
                )
            
            if options['dry_run']:
                # For dry run, show what would be processed
                from tiktok.models import SampleProductMatch
                from django.db import models
                
                matches_query = SampleProductMatch.objects.filter(
                    sample_commission_rate__isnull=False,
                    campaign_total_commission_rate__isnull=False,
                    campaign_total_commission_rate__gt=models.F('sample_commission_rate'),
                    match_status='ACTIVE'
                ).exclude(
                    affiliate_links__isnull=False
                )
                
                if options['limit']:
                    matches_query = matches_query[:options['limit']]
                
                matches = list(matches_query)
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f"📊 Would process {len(matches)} matches with better campaign commissions:"
                    )
                )
                
                for i, match in enumerate(matches[:10], 1):  # Show first 10
                    sample_rate = match.sample_commission_rate / 100
                    campaign_rate = match.campaign_total_commission_rate / 100
                    improvement = campaign_rate - sample_rate
                    
                    self.stdout.write(
                        f"  {i}. {match.creator} - {match.product_name[:40]}... "
                        f"({sample_rate:.2f}% → {campaign_rate:.2f}%, +{improvement:.2f}%)"
                    )
                
                if len(matches) > 10:
                    self.stdout.write(f"  ... and {len(matches) - 10} more")
                
                self.stdout.write(
                    self.style.SUCCESS("✅ Dry run completed - no links were generated")
                )
                return
            
            # Perform the actual link generation
            if options['verbose']:
                self.stdout.write("🔗 Starting affiliate link generation...")
            
            result = service.generate_links_for_better_commissions(limit=options['limit'])
            
            # Display results
            end_time = timezone.now()
            duration = end_time - start_time
            
            self.stdout.write("\n" + "="*60)
            self.stdout.write(
                self.style.SUCCESS("🎉 AFFILIATE LINK GENERATION COMPLETED")
            )
            self.stdout.write("="*60)
            
            # Summary statistics
            self.stdout.write(f"⏱️  Duration: {duration}")
            self.stdout.write(f"📊 Matches processed: {result['total_matches']}")
            self.stdout.write(f"🔗 Links generated: {result['links_generated']}")
            self.stdout.write(f"❌ Links failed: {result['links_failed']}")
            
            # Calculate success rate
            if result['total_matches'] > 0:
                success_rate = (result['links_generated'] / result['total_matches']) * 100
                self.stdout.write(f"📈 Success rate: {success_rate:.1f}%")
            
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
            stats = service.get_link_statistics()
            self.stdout.write(f"\n📊 Overall Affiliate Link Statistics:")
            self.stdout.write(f"   • Total links in database: {stats['total_links']}")
            self.stdout.write(f"   • Active links: {stats['active_links']}")
            self.stdout.write(f"   • Used links: {stats['used_links']}")
            self.stdout.write(f"   • Unused links: {stats['unused_links']}")
            self.stdout.write(f"   • Unique creators: {stats['unique_creators']}")
            self.stdout.write(f"   • Unique campaigns: {stats['unique_campaigns']}")
            self.stdout.write(f"   • Unique shops: {stats['unique_shops']}")
            
            if stats['average_used_commission_rate']:
                avg_rate = stats['average_used_commission_rate'] / 100
                self.stdout.write(f"   • Average commission rate: {avg_rate:.2f}%")
            
            # Final status
            if result['links_generated'] > 0:
                self.stdout.write(
                    self.style.SUCCESS(f"\n🎯 Successfully generated {result['links_generated']} affiliate links!")
                )
            else:
                self.stdout.write(
                    self.style.WARNING("\n⚠️  No affiliate links generated - check if matches with better commissions exist")
                )
            
            # Recommendations
            self.stdout.write("\n📋 Next Steps:")
            self.stdout.write("   • Check Django admin: /admin/ → TikTok → Affiliate links")
            self.stdout.write("   • Share links with creators for better commissions")
            if result['errors']:
                self.stdout.write("   • Investigate and resolve the errors shown above")
            self.stdout.write("   • Monitor link usage and performance")
            self.stdout.write("   • Run this command after new sample product matches are created")
            
        except Exception as e:
            logger.error(f"❌ Affiliate link generation command failed: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            
            self.stdout.write(
                self.style.ERROR(f"❌ Link generation failed with error: {str(e)}")
            )
            raise CommandError(f"Affiliate link generation failed: {str(e)}")
        
        finally:
            end_time = timezone.now()
            duration = end_time - start_time
            self.stdout.write(
                self.style.SUCCESS(
                    f"\n🏁 Command completed at {end_time.strftime('%Y-%m-%d %H:%M:%S')} (took {duration})"
                )
            )
