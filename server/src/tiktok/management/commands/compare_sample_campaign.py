from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone as django_timezone
from tiktok.models import TTCreator, CampaignProduct, SampleProductMatch
from tiktok.tables.sample_applications import NewSampleApplication
from core.logger import logger


class Command(BaseCommand):
    help = 'Compare product IDs between NewSampleApplication and CampaignProduct tables'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            help='Limit number of sample applications to process',
        )

    def handle(self, *args, **options):
        self.stdout.write("🔍 Comparing SampleApplication vs CampaignProduct")
        self.stdout.write("=" * 60)
        
        # Get counts
        sample_count = SampleApplication.objects.count()
        campaign_count = CampaignProduct.objects.count()
        
        self.stdout.write(f"📦 SampleApplication records: {sample_count}")
        self.stdout.write(f"📦 CampaignProduct records: {campaign_count}")
        
        if sample_count == 0:
            self.stdout.write(self.style.WARNING("⚠️ No sample applications found"))
            return
        
        if campaign_count == 0:
            self.stdout.write(self.style.WARNING("⚠️ No campaign products found"))
            return
        
        # Get sample applications
        sample_apps = SampleApplication.objects.select_related('creator').all()
        
        if options['limit']:
            sample_apps = sample_apps[:options['limit']]
            self.stdout.write(f"📊 Limited to {options['limit']} sample applications")
        
        total_count = len(sample_apps)
        self.stdout.write(f"🔍 Processing {total_count} sample applications...")
        
        # Results tracking
        results = {
            "total_sample_apps": total_count,
            "matches_found": 0,
            "matches_created": 0,
            "matches_updated": 0,
            "no_matches": 0,
            "errors": [],
            "notifications_prepared": 0,
            "notifications_validated": 0
        }
        
        # Process each sample application
        for i, sample_app in enumerate(sample_apps, 1):
            try:
                if i % 100 == 0:
                    self.stdout.write(f"🔍 Processing {i}/{total_count}...")
                
                # Search for matching campaign products (same logic as existing system)
                matching_products = CampaignProduct.objects.filter(
                    product_id=sample_app.sample_product_id
                )
                
                if not matching_products.exists():
                    results["no_matches"] += 1
                    continue
                
                # Found matches - process each one
                for campaign_product in matching_products:
                    self.stdout.write(f"✅ Match found: Sample {sample_app.sample_product_id} -> Campaign {campaign_product.product_id}")
                    
                    # Get Discord ID from creator
                    discord_id = self._get_discord_id_from_sample_app(sample_app)
                    
                    if not discord_id:
                        self.stdout.write(f"❌ Could not get Discord ID for sample app {sample_app.id}")
                        results["errors"].append(f"Missing Discord ID for sample app {sample_app.id}")
                        continue
                    
                    # Create or update match record (same logic as existing system)
                    match_created = self._create_or_update_match(
                        sample_app, 
                        campaign_product, 
                        discord_id
                    )
                    
                    if match_created:
                        results["matches_created"] += 1
                        
                        # Double-check and prepare Discord notification (but don't send)
                        self._prepare_and_validate_notification(sample_app, campaign_product, discord_id, results)
                    else:
                        results["matches_updated"] += 1
                
                results["matches_found"] += len(matching_products)
                
            except Exception as e:
                self.stdout.write(f"❌ Error processing sample app {sample_app.id}: {str(e)}")
                results["errors"].append(f"Sample app {sample_app.id}: {str(e)}")
        
        # Display results
        self.stdout.write(f"\n📊 Results Summary:")
        self.stdout.write(f"   📦 Total sample applications: {results['total_sample_apps']}")
        self.stdout.write(f"   ✅ Matches found: {results['matches_found']}")
        self.stdout.write(f"   🆕 New matches created: {results['matches_created']}")
        self.stdout.write(f"   🔄 Existing matches updated: {results['matches_updated']}")
        self.stdout.write(f"   ❌ No matches: {results['no_matches']}")
        self.stdout.write(f"   📢 Notifications prepared: {results['notifications_prepared']}")
        self.stdout.write(f"   ✅ Notifications validated: {results['notifications_validated']}")
        self.stdout.write(f"   ❌ Errors: {len(results['errors'])}")
        
        if results['errors']:
            self.stdout.write(f"\n❌ Errors encountered:")
            for error in results['errors'][:5]:  # Show first 5 errors
                self.stdout.write(f"   • {error}")
        
        # Calculate success rate
        if results['total_sample_apps'] > 0:
            success_rate = (results['matches_found'] / results['total_sample_apps']) * 100
            self.stdout.write(f"\n🎯 Success rate: {success_rate:.1f}%")
        
        self.stdout.write(f"\n✅ Comparison completed successfully!")
        self.stdout.write(f"💡 Note: Notifications were prepared and validated but NOT sent")
    
    def _get_discord_id_from_sample_app(self, sample_app):
        """Get Discord ID from sample application."""
        try:
            if sample_app.creator and hasattr(sample_app.creator, 'discord_id'):
                if hasattr(sample_app.creator.discord_id, 'discord_id'):
                    # TTCreator.discord_id is a OneToOneField to User
                    return str(sample_app.creator.discord_id.discord_id)
                else:
                    return str(sample_app.creator.discord_id)
            return None
        except Exception as e:
            return None
    
    def _create_or_update_match(self, sample_app, campaign_product, discord_id):
        """Create or update SampleProductMatch record."""
        try:
            with transaction.atomic():
                # Check if match already exists
                existing_match = SampleProductMatch.objects.filter(
                    creator=sample_app.creator,
                    product_id=sample_app.sample_product_id,
                    campaign_id=campaign_product.campaign_id
                ).first()
                
                if existing_match:
                    # Update existing match
                    # ✅ FIXED: Use calculated_commission_rate instead of total_commission_rate
                    existing_match.campaign_total_commission_rate = campaign_product.calculated_commission_rate or campaign_product.total_commission_rate
                    existing_match.campaign_creator_commission_rate = campaign_product.creator_commission_rate
                    existing_match.updated_at = django_timezone.now()
                    existing_match.save()

                    self.stdout.write(f"🔄 Updated existing match for {discord_id}")
                    return False  # Not created, updated
                else:
                    # Create new match (without main_image)
                    new_match = SampleProductMatch.objects.create(
                        creator=sample_app.creator,
                        discord_id=discord_id,
                        product_id=sample_app.sample_product_id,
                        campaign_id=campaign_product.campaign_id,
                        product_name=campaign_product.name,
                        shop_name=campaign_product.shop_name,
                        sample_commission_rate=sample_app.commission_rate or 0,
                        # ✅ FIXED: Use calculated_commission_rate instead of total_commission_rate
                        campaign_total_commission_rate=campaign_product.calculated_commission_rate or campaign_product.total_commission_rate,
                        campaign_creator_commission_rate=campaign_product.creator_commission_rate,
                        is_approved_product=sample_app.is_approved_product,
                        sample_application_id=sample_app.sample_application_id,
                        sku_id=sample_app.sku_id
                    )
                    
                    self.stdout.write(f"🆕 Created new match: {new_match.id} for {discord_id}")
                    return True  # Created
                    
        except Exception as e:
            self.stdout.write(f"❌ Error creating/updating match: {e}")
            raise
    
    def _prepare_and_validate_notification(self, sample_app, campaign_product, discord_id, results):
        """Double-check and prepare Discord notification (but don't send)."""
        try:
            results["notifications_prepared"] += 1
            
            # Double-check: Verify commission rates
            sample_commission = sample_app.commission_rate or 0
            campaign_commission = campaign_product.total_commission_rate or 0
            
            if campaign_commission <= sample_commission:
                return False
            
            # Double-check: Verify product data
            if not campaign_product.name or not campaign_product.shop_name:
                return False
            
            # Double-check: Verify creator data
            if not discord_id:
                return False
            
            # Prepare notification data (but don't send)
            improvement = campaign_commission - sample_commission
            
            self.stdout.write(f"📢 Notification prepared for {discord_id}:")
            self.stdout.write(f"   📦 Product: {campaign_product.name}")
            self.stdout.write(f"   🏪 Shop: {campaign_product.shop_name}")
            self.stdout.write(f"   📊 Commission: {sample_commission/100:.2f}% → {campaign_commission/100:.2f}% (+{improvement/100:.2f}%)")
            
            # Validation passed
            results["notifications_validated"] += 1
            return True
            
        except Exception as e:
            return False
