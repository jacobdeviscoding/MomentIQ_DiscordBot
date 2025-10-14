from django.core.management.base import BaseCommand
from core.logger import logger
from tiktok.services.sample_product_matching import SampleProductMatchingService


class Command(BaseCommand):
    help = 'Test showcase replacement with enhanced logging'

    def add_arguments(self, parser):
        parser.add_argument(
            '--creator',
            type=str,
            help='Test with specific creator (e.g., jessiaca6942)',
        )

    def handle(self, *args, **options):
        """Test showcase replacement functionality"""
        
        self.stdout.write("🧪 Testing Showcase Replacement with Enhanced Logging")
        self.stdout.write("=" * 60)
        
        try:
            # Initialize the service
            matching_service = SampleProductMatchingService()
            
            # Test with existing failed data
            self.stdout.write("1️⃣ Testing with existing failed showcase updates...")
            matching_service.test_showcase_replacement_with_existing_data()
            
            # Also try to process any new matches
            self.stdout.write("\n2️⃣ Processing any new sample applications...")
            result = matching_service.match_new_sample_applications()
            
            self.stdout.write(f"\n📊 Matching Results:")
            self.stdout.write(f"   New matches created: {result.get('new_matches_created', 0)}")
            self.stdout.write(f"   Affiliate links generated: {result.get('affiliate_links_generated', 0)}")
            self.stdout.write(f"   Showcase replacements attempted: {result.get('showcase_replacements_attempted', 0)}")
            
            self.stdout.write("\n📋 Check the following for detailed logs:")
            self.stdout.write("1. Application logs (look for 🗑️ and ➕ emoji)")
            self.stdout.write("2. ShowcaseUpdate admin: /dashboard/tiktok/showcaseupdate/")
            self.stdout.write("3. AffiliateLink admin: /dashboard/tiktok/affiliatelink/")
            
            self.stdout.write("\n🔍 Look for these log messages:")
            self.stdout.write("   • '🗑️ Removing product ... from showcase'")
            self.stdout.write("   • '🗑️ Remove API call completed'")
            self.stdout.write("   • '➕ Adding product ... back to showcase'")
            self.stdout.write("   • '➕ Add API call completed'")
            self.stdout.write("   • '❌ Remove/Add API call failed' (if there are errors)")
            
            self.stdout.write(
                self.style.SUCCESS("\n✅ Test completed! Check logs and admin for results.")
            )
            
        except Exception as e:
            logger.error(f"❌ Test failed: {str(e)}")
            self.stdout.write(
                self.style.ERROR(f"❌ Test failed: {str(e)}")
            )
            raise
