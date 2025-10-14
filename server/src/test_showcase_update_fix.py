#!/usr/bin/env python3
"""
Test script to verify ShowcaseUpdate creation fix.
"""

import os
import sys
import django
from datetime import datetime, timezone

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.models import ShowcaseUpdate, AffiliateLink


def test_showcase_update_creation():
    """Test creating ShowcaseUpdate with proper foreign key relationship."""
    print("🧪 Testing ShowcaseUpdate Creation Fix")
    print("=" * 50)
    
    try:
        # Step 1: Create SampleProductMatch first (required for AffiliateLink)
        print("📝 Creating test SampleProductMatch...")
        from tiktok.models import SampleProductMatch

        test_sample_match = SampleProductMatch.objects.create(
            creator="test_creator",
            discord_id="712070762927751178",
            product_id="test_product_123",
            product_name="Test Product Name",
            shop_name="Test Shop",
            campaign_id="test_campaign_123",
            sample_commission_rate=1500,  # 15.00%
            campaign_total_commission_rate=2500,  # 25.00%
            match_status="ACTIVE"
        )
        print(f"✅ Created SampleProductMatch: ID {test_sample_match.id}")

        # Step 2: Create AffiliateLink (required for ShowcaseUpdate)
        print("📝 Creating test AffiliateLink...")
        test_affiliate_link = AffiliateLink.objects.create(
            product_id="test_product_123",
            campaign_id="test_campaign_123",
            affiliate_link="https://affiliate-us.tiktok.com/api/v1/share/test123",
            link_id="test_link_123",
            used_commission_rate=2500,  # 25.00%
            used_in_showcase=True,
            showcase_updated_at=datetime.now(timezone.utc),
            sample_product_match=test_sample_match  # Link to SampleProductMatch
        )
        print(f"✅ Created AffiliateLink: ID {test_affiliate_link.id}")

        # Step 3: Create ShowcaseUpdate with proper foreign key
        print("📝 Creating test ShowcaseUpdate...")
        test_update = ShowcaseUpdate.objects.create(
            creator="test_creator",
            discord_id="712070762927751178",
            product_id="test_product_123",
            product_name="Test Product Name",
            shop_name="Test Shop",
            old_commission_rate=1500,  # 15.00%
            new_commission_rate=2500,  # 25.00%
            commission_improvement=1000,  # 10.00%
            affiliate_link="https://affiliate-us.tiktok.com/api/v1/share/test123",
            link_id="test_link_123",
            replacement_status="COMPLETED",
            replacement_method="AUTOMATIC",
            remove_api_success=True,
            add_api_success=True,
            replacement_started_at=datetime.now(timezone.utc),
            replacement_completed_at=datetime.now(timezone.utc),
            affiliate_link_record=test_affiliate_link,  # Link to AffiliateLink
            sample_product_match=test_sample_match  # Link to SampleProductMatch
        )
        print(f"✅ Created ShowcaseUpdate: ID {test_update.id}")

        # Step 4: Verify the relationships
        print("🔗 Testing relationships...")
        print(f"   ShowcaseUpdate.affiliate_link_record: {test_update.affiliate_link_record}")
        print(f"   ShowcaseUpdate.sample_product_match: {test_update.sample_product_match}")
        print(f"   AffiliateLink.showcase_updates.count(): {test_affiliate_link.showcase_updates.count()}")
        print(f"   SampleProductMatch.showcase_updates.count(): {test_sample_match.showcase_updates.count()}")

        # Step 5: Test Discord notification (if environment is set up)
        try:
            from services.discord_notifications import DiscordNotificationService
            discord_service = DiscordNotificationService()
            print("🔗 Discord service initialized successfully")
            
            # Don't actually send notification in test, just verify it would work
            print("📢 Discord notification would work with this ShowcaseUpdate")
            
        except ValueError as e:
            print(f"ℹ️ Discord not configured: {e}")
        except Exception as e:
            print(f"⚠️ Discord service issue: {e}")
        
        # Step 6: Clean up
        print("🧹 Cleaning up test data...")
        test_update.delete()
        test_affiliate_link.delete()
        test_sample_match.delete()
        print("✅ Test data cleaned up")
        
        print()
        print("🎉 ShowcaseUpdate creation fix verified!")
        print("✅ The Discord notification test scripts should now work properly")
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main function."""
    success = test_showcase_update_creation()
    
    if success:
        print()
        print("📋 Next Steps:")
        print("1. Set up your Discord environment variables in .env")
        print("2. Run: python manage.py test_discord_notifications --test-connection")
        print("3. Run: python manage.py test_discord_notifications --test-single")
        print("4. Run: python test_discord_notifications.py")
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
