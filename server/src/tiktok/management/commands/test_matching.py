from django.core.management.base import BaseCommand
from django.db import transaction
from tiktok.models import NewSampleApplication, CampaignProduct, SampleProductMatch
from tiktok.services.sample_product_matching import SampleProductMatchingService
from core.logger import logger


class Command(BaseCommand):
    help = 'Test sample product matching with detailed error reporting'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            default=5,
            help='Limit number of sample applications to process (default: 5)'
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output'
        )

    def handle(self, *args, **options):
        """Test the sample product matching process"""
        
        limit = options['limit']
        verbose = options['verbose']
        
        self.stdout.write("🔍 Testing Sample Product Matching")
        self.stdout.write("=" * 50)
        
        # Check data availability
        sample_apps = NewSampleApplication.objects.all()
        campaign_products = CampaignProduct.objects.all()
        existing_matches = SampleProductMatch.objects.all()
        
        self.stdout.write(f"📊 Data Overview:")
        self.stdout.write(f"   📋 Sample Applications: {sample_apps.count()}")
        self.stdout.write(f"   📦 Campaign Products: {campaign_products.count()}")
        self.stdout.write(f"   🎯 Existing Matches: {existing_matches.count()}")
        
        if sample_apps.count() == 0:
            self.stdout.write(self.style.WARNING("⚠️ No sample applications found"))
            return
        
        if campaign_products.count() == 0:
            self.stdout.write(self.style.WARNING("⚠️ No campaign products found"))
            return
        
        # Show sample data
        if verbose:
            self.stdout.write(f"\n📋 Sample Applications (first 3):")
            for i, app in enumerate(sample_apps[:3], 1):
                self.stdout.write(f"   {i}. Creator: {app.creator}")
                self.stdout.write(f"      Sample App ID: {app.sample_application_id}")
                self.stdout.write(f"      Sample Product ID: {app.sample_product_id}")
                self.stdout.write(f"      Product Title: {app.product_title}")
                self.stdout.write(f"      Discord ID: {app.discord_id}")
                commission = f"{app.commission_rate/100:.2f}%" if app.commission_rate else "N/A"
                self.stdout.write(f"      Commission: {commission}")
                self.stdout.write("")
        
        # Look for potential matches
        self.stdout.write(f"🔍 Looking for potential matches...")
        potential_matches = []
        
        for sample_app in sample_apps[:10]:  # Check first 10 sample apps
            matching_products = campaign_products.filter(product_id=sample_app.sample_product_id)
            if matching_products.exists():
                for product in matching_products:
                    potential_matches.append((sample_app, product))
        
        self.stdout.write(f"   Found {len(potential_matches)} potential matches")
        
        if len(potential_matches) == 0:
            self.stdout.write(self.style.WARNING("   ❌ No potential matches found - product IDs don't overlap"))
            return
        
        # Show potential matches
        if verbose:
            self.stdout.write(f"\n🎯 Potential Matches:")
            for i, (sample_app, campaign_product) in enumerate(potential_matches[:3], 1):
                sample_commission = sample_app.commission_rate / 100 if sample_app.commission_rate else 0
                campaign_commission = campaign_product.total_commission_rate / 100 if campaign_product.total_commission_rate else 0
                improvement = campaign_commission - sample_commission
                
                self.stdout.write(f"   {i}. {sample_app.creator} | {sample_app.sample_product_id}")
                self.stdout.write(f"      Sample: {sample_commission:.2f}% | Campaign: {campaign_commission:.2f}% | Improvement: +{improvement:.2f}%")
                self.stdout.write(f"      Product: {campaign_product.name[:50]}")
                self.stdout.write("")
        
        # Test the matching service
        self.stdout.write(f"🧪 Testing matching service with limit={limit}...")
        
        try:
            matching_service = SampleProductMatchingService()
            result = matching_service.match_new_sample_applications(limit=limit)
            
            self.stdout.write(self.style.SUCCESS("✅ Matching completed:"))
            self.stdout.write(f"   📊 Sample apps processed: {result['total_sample_apps']}")
            self.stdout.write(f"   🎯 Matches found: {result['matches_found']}")
            self.stdout.write(f"   ✅ New matches created: {result['matches_created']}")
            self.stdout.write(f"   🔄 Existing matches updated: {result['matches_updated']}")
            self.stdout.write(f"   ❌ No matches: {result['no_matches']}")
            self.stdout.write(f"   🚨 Errors: {len(result['errors'])}")
            
            if result['errors']:
                self.stdout.write(f"\n🚨 Errors encountered:")
                for i, error in enumerate(result['errors'][:5], 1):
                    self.stdout.write(f"   {i}. {error}")
                if len(result['errors']) > 5:
                    self.stdout.write(f"   ... and {len(result['errors']) - 5} more errors")
            
            # Check if any matches were actually created
            final_matches = SampleProductMatch.objects.all()
            self.stdout.write(f"\n📊 Final match count: {final_matches.count()}")
            
            if final_matches.count() > existing_matches.count():
                new_matches = final_matches.count() - existing_matches.count()
                self.stdout.write(self.style.SUCCESS(f"   ✅ {new_matches} new matches created!"))
                
                # Show the new matches
                latest_matches = final_matches.order_by('-created_at')[:3]
                self.stdout.write(f"\n🎯 Latest Matches:")
                for match in latest_matches:
                    sample_rate = match.sample_commission_rate / 100 if match.sample_commission_rate else 0
                    campaign_rate = match.campaign_total_commission_rate / 100 if match.campaign_total_commission_rate else 0
                    improvement = campaign_rate - sample_rate
                    
                    self.stdout.write(f"   • {match.creator} | {match.product_id}")
                    self.stdout.write(f"     Sample: {sample_rate:.2f}% | Campaign: {campaign_rate:.2f}% | +{improvement:.2f}%")
                    self.stdout.write(f"     Product: {match.product_name}")
            else:
                self.stdout.write(self.style.WARNING("   ⚠️ No new matches were created"))
            
            # Success summary
            if result['matches_created'] > 0:
                self.stdout.write(self.style.SUCCESS(f"\n🎉 SUCCESS! Created {result['matches_created']} new matches"))
            elif len(result['errors']) == 0:
                self.stdout.write(self.style.SUCCESS(f"\n✅ SUCCESS! No errors occurred (may have updated existing matches)"))
            else:
                self.stdout.write(self.style.ERROR(f"\n❌ ISSUES! {len(result['errors'])} errors occurred"))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Matching service failed: {str(e)}"))
            import traceback
            traceback.print_exc()
        
        self.stdout.write(f"\n📋 Next Steps:")
        self.stdout.write(f"1. Check Django admin: /dashboard/tiktok/sampleproductmatch/")
        self.stdout.write(f"2. Run full matching: python manage.py match_sample_products --verbose")
        self.stdout.write(f"3. Check affiliate links: /dashboard/tiktok/affiliatelink/")
