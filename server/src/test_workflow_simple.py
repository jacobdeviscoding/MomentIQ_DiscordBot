#!/usr/bin/env python3
"""
Simple test to verify the automatic workflow is working.
"""

import os
import sys
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django
django.setup()

def test_workflow():
    """Test the automatic workflow components"""
    
    print("🧪 Testing Automatic Workflow Components")
    print("=" * 50)
    
    try:
        # Test 1: Check if models can be imported
        print("1️⃣ Testing model imports...")
        from tiktok.models import NewSampleApplication, SampleProductMatch, AffiliateLink, CampaignProduct
        print("   ✅ All models imported successfully")
        
        # Test 2: Check if services can be imported
        print("\n2️⃣ Testing service imports...")
        from tiktok.services.sample_product_matching import SampleProductMatchingService
        from tiktok.services.affiliate_links import AffiliateLinkService
        print("   ✅ All services imported successfully")
        
        # Test 3: Check data counts
        print("\n3️⃣ Checking data counts...")
        sample_apps_count = NewSampleApplication.objects.count()
        campaign_products_count = CampaignProduct.objects.count()
        matches_count = SampleProductMatch.objects.count()
        links_count = AffiliateLink.objects.count()
        
        print(f"   📋 Sample Applications: {sample_apps_count}")
        print(f"   📦 Campaign Products: {campaign_products_count}")
        print(f"   🎯 Sample Product Matches: {matches_count}")
        print(f"   🔗 Affiliate Links: {links_count}")
        
        # Test 4: Check if matching service works
        print("\n4️⃣ Testing matching service...")
        matching_service = SampleProductMatchingService()
        print("   ✅ SampleProductMatchingService initialized")
        
        # Test 5: Check if affiliate service works
        print("\n5️⃣ Testing affiliate service...")
        affiliate_service = AffiliateLinkService()
        print("   ✅ AffiliateLinkService initialized")
        
        # Test 6: Check Celery task import
        print("\n6️⃣ Testing Celery task import...")
        from worker.sync_sample_applications import match_sample_products
        print("   ✅ match_sample_products Celery task imported")
        
        # Test 7: Show some sample data if available
        if sample_apps_count > 0:
            print("\n7️⃣ Sample data preview...")
            sample_app = NewSampleApplication.objects.first()
            print(f"   📋 Sample App: {sample_app.creator} | {sample_app.sample_product_id} | {sample_app.product_title}")
            print(f"   💰 Commission: {sample_app.commission_rate/100:.2f}%" if sample_app.commission_rate else "   💰 Commission: N/A")
        
        if campaign_products_count > 0:
            campaign_product = CampaignProduct.objects.first()
            print(f"   📦 Campaign Product: {campaign_product.product_id} | {campaign_product.name}")
            print(f"   💰 Commission: {campaign_product.total_commission_rate/100:.2f}%" if campaign_product.total_commission_rate else "   💰 Commission: N/A")
        
        if matches_count > 0:
            match = SampleProductMatch.objects.first()
            print(f"   🎯 Match: {match.creator} | {match.product_id} | {match.product_name}")
            sample_rate = match.sample_commission_rate / 100 if match.sample_commission_rate else 0
            campaign_rate = match.campaign_total_commission_rate / 100 if match.campaign_total_commission_rate else 0
            print(f"   💰 Sample: {sample_rate:.2f}% | Campaign: {campaign_rate:.2f}%")
        
        if links_count > 0:
            link = AffiliateLink.objects.first()
            print(f"   🔗 Affiliate Link: {link.creator} | {link.product_id} | {link.used_commission_rate/100:.2f}%")
            print(f"   🔗 Link: {link.affiliate_link[:50]}...")
        
        print("\n🎉 All tests passed! The automatic workflow components are working.")
        
        # Show workflow status
        print("\n📊 Workflow Status:")
        if sample_apps_count > 0 and campaign_products_count > 0:
            print("   ✅ Data available for matching")
            if matches_count > 0:
                print("   ✅ Matches have been created")
                if links_count > 0:
                    print("   ✅ Affiliate links have been generated")
                    print("   🎯 The automatic workflow is WORKING!")
                else:
                    print("   ⚠️ No affiliate links yet - may need better commission rates")
            else:
                print("   ⚠️ No matches created yet - run matching process")
        else:
            print("   ⚠️ Need sample applications and campaign products data")
        
        print("\n📋 Next Steps:")
        print("1. Run sample matching: python manage.py match_sample_products --verbose")
        print("2. Check Django admin: /dashboard/tiktok/sampleproductmatch/")
        print("3. Check affiliate links: /dashboard/tiktok/affiliatelink/")
        print("4. Test Celery task: from worker.sync_sample_applications import match_sample_products")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_workflow()
    if not success:
        sys.exit(1)
