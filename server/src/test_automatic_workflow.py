#!/usr/bin/env python3
"""
Test script to verify that affiliate links and showcase replacement 
happen automatically when Sample Product Matches are created.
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

def test_automatic_workflow():
    """Test that affiliate links are generated automatically when matches are created"""
    
    print("🧪 Testing Automatic Affiliate Link Generation")
    print("=" * 60)
    
    # Check current state
    initial_matches = SampleProductMatch.objects.count()
    initial_links = AffiliateLink.objects.count()
    
    print(f"📊 Initial State:")
    print(f"   🎯 Sample Product Matches: {initial_matches}")
    print(f"   🔗 Affiliate Links: {initial_links}")
    
    # Check if we have sample applications and campaign products
    sample_apps = NewSampleApplication.objects.all()
    campaign_products = CampaignProduct.objects.all()
    
    print(f"\n📋 Available Data:")
    print(f"   📋 Sample Applications: {sample_apps.count()}")
    print(f"   📦 Campaign Products: {campaign_products.count()}")
    
    if sample_apps.count() == 0:
        print("\n⚠️ No sample applications found. Please run:")
        print("   python manage.py sync_sample_applications")
        return
    
    if campaign_products.count() == 0:
        print("\n⚠️ No campaign products found. Please run:")
        print("   python manage.py sync_campaign_products")
        return
    
    # Show some sample data
    print(f"\n📋 Sample Applications (first 3):")
    for app in sample_apps[:3]:
        print(f"   • {app.creator} | {app.sample_product_id} | {app.product_name}")
        print(f"     Sample Commission: {app.sample_commission_rate/100:.2f}%" if app.sample_commission_rate else "     Sample Commission: N/A")
    
    print(f"\n📦 Campaign Products (first 3):")
    for product in campaign_products[:3]:
        print(f"   • {product.product_id} | {product.name}")
        print(f"     Campaign Commission: {product.total_commission_rate/100:.2f}%" if product.total_commission_rate else "     Campaign Commission: N/A")
    
    # Run the matching process
    print(f"\n🔄 Running Sample Product Matching...")
    print("=" * 40)
    
    try:
        matching_service = SampleProductMatchingService()
        result = matching_service.match_new_sample_applications(limit=5)
        
        print(f"✅ Matching Results:")
        print(f"   📊 Sample apps processed: {result['total_sample_apps']}")
        print(f"   🎯 Matches found: {result['matches_found']}")
        print(f"   ✅ New matches created: {result['matches_created']}")
        print(f"   🔄 Existing matches updated: {result['matches_updated']}")
        print(f"   ❌ No matches: {result['no_matches']}")
        
        if result['errors']:
            print(f"   🚨 Errors: {len(result['errors'])}")
            for error in result['errors'][:2]:
                print(f"      - {error}")
        
    except Exception as e:
        print(f"❌ Matching failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return
    
    # Check final state
    final_matches = SampleProductMatch.objects.count()
    final_links = AffiliateLink.objects.count()
    
    print(f"\n📊 Final State:")
    print(f"   🎯 Sample Product Matches: {final_matches} (+{final_matches - initial_matches})")
    print(f"   🔗 Affiliate Links: {final_links} (+{final_links - initial_links})")
    
    # Show created matches with commission comparison
    if final_matches > initial_matches:
        print(f"\n🎯 New Sample Product Matches:")
        new_matches = SampleProductMatch.objects.all().order_by('-created_at')[:3]
        
        for match in new_matches:
            sample_rate = match.sample_commission_rate / 100 if match.sample_commission_rate else 0
            campaign_rate = match.campaign_total_commission_rate / 100 if match.campaign_total_commission_rate else 0
            improvement = campaign_rate - sample_rate if sample_rate and campaign_rate else 0
            
            print(f"   • {match.creator} | {match.product_id} | {match.product_name}")
            print(f"     Sample: {sample_rate:.2f}% | Campaign: {campaign_rate:.2f}% | Improvement: +{improvement:.2f}%")
            
            # Check if affiliate link was created automatically
            affiliate_link = AffiliateLink.objects.filter(
                product_id=match.product_id,
                creator=match.creator,
                campaign_id=match.campaign_id
            ).first()
            
            if affiliate_link:
                print(f"     ✅ Affiliate link created automatically: {affiliate_link.affiliate_link[:50]}...")
                print(f"     🔄 Used in showcase: {affiliate_link.used_in_showcase}")
            else:
                if campaign_rate > sample_rate:
                    print(f"     ❌ Affiliate link should have been created (campaign > sample)")
                else:
                    print(f"     ℹ️ No affiliate link needed (campaign <= sample)")
    
    # Show created affiliate links
    if final_links > initial_links:
        print(f"\n🔗 New Affiliate Links:")
        new_links = AffiliateLink.objects.all().order_by('-generated_at')[:3]
        
        for link in new_links:
            print(f"   • {link.creator} | {link.product_id} | {link.used_commission_rate/100:.2f}%")
            print(f"     Link: {link.affiliate_link[:50]}...")
            print(f"     Used in showcase: {link.used_in_showcase}")
            print(f"     Showcase updated: {link.showcase_updated_at}")
    
    # Summary
    print(f"\n🎉 Test Results:")
    if final_links > initial_links:
        print(f"   ✅ Automatic affiliate link generation is WORKING!")
        print(f"   ✅ Created {final_links - initial_links} affiliate links automatically")
    else:
        print(f"   ⚠️ No new affiliate links created")
        print(f"   ℹ️ This could mean:")
        print(f"      - No matches found with better campaign commissions")
        print(f"      - Affiliate links already exist for these products")
        print(f"      - Commission rates are missing from data")
    
    print(f"\n📋 Next Steps:")
    print(f"1. Check Django admin: /admin/ → TikTok → Sample product matches")
    print(f"2. Check Django admin: /admin/ → TikTok → Affiliate links")
    print(f"3. Run the full daily workflow:")
    print(f"   python manage.py sync_sample_applications")
    print(f"   python manage.py match_sample_products")
    print(f"4. Or test the Celery task:")
    print(f"   from worker.sync_sample_applications import match_sample_products")
    print(f"   result = match_sample_products()")

if __name__ == "__main__":
    try:
        test_automatic_workflow()
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
