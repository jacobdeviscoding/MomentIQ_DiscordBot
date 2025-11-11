#!/usr/bin/env python3
"""
Script to compare product IDs between SampleApplication and CampaignProduct tables.
Uses the same matching logic as the existing system but works with SampleApplication instead of NewSampleApplication.
Double-checks before sending Discord notifications (but doesn't actually send them).
"""

import os
import sys
import django
from pathlib import Path
from datetime import datetime, timezone

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from core.logger import logger
from tiktok.models import TTCreator, CampaignProduct, SampleProductMatch
from tiktok.tables.sample_applications import SampleApplication
from django.db import transaction
from django.utils import timezone as django_timezone


class SampleApplicationMatchingService:
    """
    Service to match SampleApplication records with CampaignProduct records.
    Uses the same logic as the existing matching system but works with SampleApplication table.
    """
    
    def __init__(self):
        self.results = {
            "total_sample_apps": 0,
            "matches_found": 0,
            "matches_created": 0,
            "matches_updated": 0,
            "no_matches": 0,
            "errors": [],
            "notifications_prepared": 0,
            "notifications_validated": 0
        }
    
    def compare_and_match_products(self, limit=None):
        """
        Compare product IDs between SampleApplication and CampaignProduct tables.
        Follow the same workflow as the existing matching service.
        """
        logger.info("🔍 Starting SampleApplication vs CampaignProduct matching")
        
        # Get all sample applications (not just new ones)
        sample_applications = SampleApplication.objects.select_related('creator').all()
        
        if limit:
            sample_applications = sample_applications[:limit]
            logger.info(f"📊 Limited to {limit} sample applications")
        
        total_count = sample_applications.count()
        self.results["total_sample_apps"] = total_count
        
        logger.info(f"📦 Found {total_count} sample applications to process")
        
        if total_count == 0:
            logger.warning("⚠️ No sample applications found in database")
            return self.results
        
        # Process each sample application
        matches_found = 0
        matches_created = 0
        matches_updated = 0
        no_matches = 0
        
        for i, sample_app in enumerate(sample_applications, 1):
            try:
                # logger.debug(f"🔍 Processing sample app {i}/{total_count}: {sample_app.sample_product_id}")
                
                # Search for matching campaign products (same logic as existing system)
                matching_products = CampaignProduct.objects.filter(
                    product_id=sample_app.sample_product_id
                )
                
                if not matching_products.exists():
                    # logger.debug(f"❌ No campaign product found for sample product ID: {sample_app.sample_product_id}")
                    no_matches += 1
                    continue
                
                # Found matches - process each one
                for campaign_product in matching_products:
                    # logger.info(f"✅ Match found: Sample {sample_app.sample_product_id} -> Campaign {campaign_product.product_id}")
                    
                    # Get Discord ID from creator
                    discord_id = self._get_discord_id_from_sample_app(sample_app)
                    
                    if not discord_id:
                        logger.error(f"❌ Could not get Discord ID for sample app {sample_app.id}")
                        self.results["errors"].append(f"Missing Discord ID for sample app {sample_app.id}")
                        continue
                    
                    # Create or update match record (same logic as existing system)
                    match_created = self._create_or_update_match(
                        sample_app, 
                        campaign_product, 
                        discord_id
                    )
                    
                    if match_created:
                        matches_created += 1
                        
                        # Double-check and prepare Discord notification (but don't send)
                        self._prepare_and_validate_notification(sample_app, campaign_product, discord_id)
                    else:
                        matches_updated += 1
                
                matches_found += len(matching_products)
                
            except Exception as e:
                logger.error(f"❌ Error processing sample app {sample_app.id}: {str(e)}")
                self.results["errors"].append(f"Sample app {sample_app.id}: {str(e)}")
        
        # Update results
        self.results.update({
            "matches_found": matches_found,
            "matches_created": matches_created,
            "matches_updated": matches_updated,
            "no_matches": no_matches
        })
        
        logger.info(f"🎯 Matching completed:")
        logger.info(f"   📊 Total sample apps: {total_count}")
        logger.info(f"   ✅ Matches found: {matches_found}")
        logger.info(f"   🆕 New matches created: {matches_created}")
        logger.info(f"   🔄 Existing matches updated: {matches_updated}")
        logger.info(f"   ❌ No matches: {no_matches}")
        logger.info(f"   📢 Notifications prepared: {self.results['notifications_prepared']}")
        logger.info(f"   ✅ Notifications validated: {self.results['notifications_validated']}")
        
        return self.results
    
    def _get_discord_id_from_sample_app(self, sample_app):
        """
        Get Discord ID from sample application (same logic as existing system).
        """
        try:
            if sample_app.creator and hasattr(sample_app.creator, 'discord_id'):
                if hasattr(sample_app.creator.discord_id, 'discord_id'):
                    # TTCreator.discord_id is a OneToOneField to User
                    return str(sample_app.creator.discord_id.discord_id)
                else:
                    return str(sample_app.creator.discord_id)
            return None
        except Exception as e:
            logger.error(f"❌ Error getting Discord ID from sample app: {e}")
            return None
    
    def _create_or_update_match(self, sample_app, campaign_product, discord_id):
        """
        Create or update SampleProductMatch record (same logic as existing system).
        """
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

                    # logger.debug(f"🔄 Updated existing match for {discord_id}")
                    return False  # Not created, updated
                else:
                    # Create new match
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
                    
                    logger.info(f"🆕 Created new match: {new_match.id} for {discord_id}")
                    return True  # Created
                    
        except Exception as e:
            logger.error(f"❌ Error creating/updating match: {e}")
            raise
    
    def _prepare_and_validate_notification(self, sample_app, campaign_product, discord_id):
        """
        Double-check and prepare Discord notification (but don't send).
        Same validation logic as existing system.
        """
        try:
            self.results["notifications_prepared"] += 1
            
            # Double-check: Verify commission rates
            sample_commission = sample_app.commission_rate or 0
            campaign_commission = campaign_product.total_commission_rate or 0
            
            if campaign_commission <= sample_commission:
                logger.debug(f"⚠️ Campaign commission ({campaign_commission/100:.2f}%) not higher than sample commission ({sample_commission/100:.2f}%)")
                return False
            
            # Double-check: Verify product data
            if not campaign_product.name:
                logger.warning(f"⚠️ Missing product name for {campaign_product.product_id}")
                return False
            
            if not campaign_product.shop_name:
                logger.warning(f"⚠️ Missing shop name for {campaign_product.product_id}")
                return False
            
            # Double-check: Verify creator data
            if not discord_id:
                logger.warning(f"⚠️ Missing Discord ID for notification")
                return False
            
            # Prepare notification data (but don't send)
            improvement = campaign_commission - sample_commission
            notification_data = {
                "discord_id": discord_id,
                "product_id": sample_app.sample_product_id,
                "product_name": campaign_product.name,
                "shop_name": campaign_product.shop_name,
                "old_commission": sample_commission / 100,
                "new_commission": campaign_commission / 100,
                "improvement": improvement / 100
            }
            
            logger.info(f"📢 Notification prepared for {discord_id}:")
            logger.info(f"   📦 Product: {notification_data['product_name']}")
            logger.info(f"   🏪 Shop: {notification_data['shop_name']}")
            logger.info(f"   📊 Commission: {notification_data['old_commission']:.2f}% → {notification_data['new_commission']:.2f}% (+{notification_data['improvement']:.2f}%)")
            
            # Validation passed
            self.results["notifications_validated"] += 1
            logger.debug(f"✅ Notification validation passed for {discord_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error preparing notification: {e}")
            return False


def main():
    """Main function to run the comparison."""
    print("🔍 SampleApplication vs CampaignProduct Comparison")
    print("=" * 60)
    
    try:
        # Initialize the service
        service = SampleApplicationMatchingService()
        
        # Run the comparison (no limit - process all records)
        results = service.compare_and_match_products()
        
        # Display results
        print(f"\n📊 Results Summary:")
        print(f"   📦 Total sample applications: {results['total_sample_apps']}")
        print(f"   ✅ Matches found: {results['matches_found']}")
        print(f"   🆕 New matches created: {results['matches_created']}")
        print(f"   🔄 Existing matches updated: {results['matches_updated']}")
        print(f"   ❌ No matches: {results['no_matches']}")
        print(f"   📢 Notifications prepared: {results['notifications_prepared']}")
        print(f"   ✅ Notifications validated: {results['notifications_validated']}")
        print(f"   ❌ Errors: {len(results['errors'])}")
        
        if results['errors']:
            print(f"\n❌ Errors encountered:")
            for error in results['errors'][:5]:  # Show first 5 errors
                print(f"   • {error}")
        
        # Calculate success rate
        if results['total_sample_apps'] > 0:
            success_rate = (results['matches_found'] / results['total_sample_apps']) * 100
            print(f"\n🎯 Success rate: {success_rate:.1f}%")
        
        print(f"\n✅ Comparison completed successfully!")
        print(f"💡 Note: Notifications were prepared and validated but NOT sent")
        
    except Exception as e:
        print(f"\n❌ Script failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
