#!/usr/bin/env python3
"""
Test script for the complete automatic workflow:
1. Sample applications sync
2. Sample product matching
3. Affiliate link generation
4. Showcase product replacement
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

from tiktok.models import NewSampleApplication, SampleProductMatch, AffiliateLink, CampaignProduct
from tiktok.services.sample_product_matching import SampleProductMatchingService
from tiktok.services.affiliate_links import AffiliateLinkService

def test_complete_workflow():
    """Test the complete automatic workflow"""
    
    print("🧪 Testing Complete Automatic Workflow")
    print("=" * 60)
    
    # Step 1: Check sample applications
    sample_apps = NewSampleApplication.objects.all()
    print(f"📋 Sample Applications: {sample_apps.count()}")
    
    if sample_apps.count() > 0:
        print("   Sample applications found:")
        for app in sample_apps[:3]:
            print(f"   • {app.creator} | {app.sample_product_id} | {app.product_name}")
    
    # Step 2: Check campaign products
    campaign_products = CampaignProduct.objects.all()
    print(f"📦 Campaign Products: {campaign_products.count()}")
    
    if campaign_products.count() > 0:
        print("   Campaign products found:")
        for product in campaign_products[:3]:
            print(f"   • {product.product_id} | {product.name} | {product.total_commission_rate/100:.2f}%")
    
    # Step 3: Check existing matches
    existing_matches = SampleProductMatch.objects.all()
    print(f"🎯 Existing Sample Product Matches: {existing_matches.count()}")
    
    # Step 4: Check existing affiliate links
    existing_links = AffiliateLink.objects.all()
    print(f"🔗 Existing Affiliate Links: {existing_links.count()}")
    
    print("\n" + "=" * 60)
    print("🔄 TESTING WORKFLOW STEPS")
    print("=" * 60)
    
    # Test Step 1: Sample Product Matching
    print("\n1️⃣ Testing Sample Product Matching...")
    try:
        matching_service = SampleProductMatchingService()
        matching_result = matching_service.match_new_sample_applications(limit=5)
        
        print(f"   ✅ Matching completed:")
        print(f"   📊 Sample apps processed: {matching_result['total_sample_apps']}")
        print(f"   🎯 Matches found: {matching_result['matches_found']}")
        print(f"   ✅ New matches created: {matching_result['matches_created']}")
        print(f"   🔄 Existing matches updated: {matching_result['matches_updated']}")
        
        if matching_result['errors']:
            print(f"   ❌ Errors: {len(matching_result['errors'])}")
            for error in matching_result['errors'][:2]:
                print(f"      - {error}")
        
    except Exception as e:
        print(f"   ❌ Matching failed: {str(e)}")
        return
    
    # Test Step 2: Affiliate Link Generation
    print("\n2️⃣ Testing Affiliate Link Generation...")
    try:
        affiliate_service = AffiliateLinkService()
        affiliate_result = affiliate_service.generate_links_for_better_commissions(limit=3)
        
        print(f"   ✅ Affiliate link generation completed:")
        print(f"   📊 Matches processed: {affiliate_result['total_matches']}")
        print(f"   🔗 Links generated: {affiliate_result['links_generated']}")
        print(f"   🔄 Showcase replacements: {affiliate_result.get('showcase_replacements', 0)}")
        
        if affiliate_result['errors']:
            print(f"   ❌ Errors: {len(affiliate_result['errors'])}")
            for error in affiliate_result['errors'][:2]:
                print(f"      - {error}")
        
    except Exception as e:
        print(f"   ❌ Affiliate link generation failed: {str(e)}")
    
    # Final Status
    print("\n" + "=" * 60)
    print("📊 FINAL STATUS")
    print("=" * 60)
    
    final_matches = SampleProductMatch.objects.all()
    final_links = AffiliateLink.objects.all()
    
    print(f"🎯 Total Sample Product Matches: {final_matches.count()}")
    print(f"🔗 Total Affiliate Links: {final_links.count()}")
    
    # Show some examples
    if final_matches.count() > 0:
        print("\n📋 Sample Product Matches:")
        for match in final_matches[:3]:
            sample_rate = match.sample_commission_rate / 100 if match.sample_commission_rate else 0
            campaign_rate = match.campaign_total_commission_rate / 100 if match.campaign_total_commission_rate else 0
            improvement = campaign_rate - sample_rate if sample_rate and campaign_rate else 0
            
            print(f"   • {match.creator} | {match.product_id} | {match.product_name}")
            print(f"     Sample: {sample_rate:.2f}% | Campaign: {campaign_rate:.2f}% | Improvement: +{improvement:.2f}%")
    
    if final_links.count() > 0:
        print("\n🔗 Affiliate Links:")
        for link in final_links[:3]:
            print(f"   • {link.creator} | {link.product_id} | {link.used_commission_rate/100:.2f}%")
            print(f"     Link: {link.affiliate_link[:50]}...")
            print(f"     Used in showcase: {link.used_in_showcase}")
    
    print("\n🎉 Workflow test completed!")
    
    # Show next steps
    print("\n📋 Next Steps:")
    print("1. Run the actual Celery tasks:")
    print("   python manage.py sync_sample_applications")
    print("   python manage.py match_sample_products")
    print("   python manage.py replace_showcase_products")
    print()
    print("2. Or test the Celery tasks directly:")
    print("   from worker.sync_sample_applications import match_sample_products")
    print("   result = match_sample_products.delay()")
    print()
    print("3. Check the automatic scheduling:")
    print("   - Sample apps sync: Daily at GMT+0 00:05 AM")
    print("   - Sample matching: Daily at GMT+0 00:20 AM")
    print("   - Showcase sync: Daily at GMT+0 00:00 AM")

if __name__ == "__main__":
    try:
        test_complete_workflow()
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
