#!/usr/bin/env python3
"""
Debug script to test sample product matching with detailed error reporting.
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

from tiktok.models import NewSampleApplication, CampaignProduct, SampleProductMatch
from tiktok.services.sample_product_matching import SampleProductMatchingService

def debug_matching():
    """Debug the sample product matching process"""
    
    print("🔍 Debugging Sample Product Matching")
    print("=" * 50)
    
    # Check data availability
    sample_apps = NewSampleApplication.objects.all()
    campaign_products = CampaignProduct.objects.all()
    existing_matches = SampleProductMatch.objects.all()
    
    print(f"📊 Data Overview:")
    print(f"   📋 Sample Applications: {sample_apps.count()}")
    print(f"   📦 Campaign Products: {campaign_products.count()}")
    print(f"   🎯 Existing Matches: {existing_matches.count()}")
    
    if sample_apps.count() == 0:
        print("\n⚠️ No sample applications found. Run: python manage.py sync_sample_applications")
        return
    
    if campaign_products.count() == 0:
        print("\n⚠️ No campaign products found. Run: python manage.py sync_campaign_products")
        return
    
    # Show sample data
    print(f"\n📋 Sample Applications (first 3):")
    for i, app in enumerate(sample_apps[:3], 1):
        print(f"   {i}. Creator: {app.creator}")
        print(f"      Sample App ID: {app.sample_application_id}")
        print(f"      Sample Product ID: {app.sample_product_id}")
        print(f"      Product Title: {app.product_title}")
        print(f"      Discord ID: {app.discord_id}")
        print(f"      Commission: {app.commission_rate/100:.2f}%" if app.commission_rate else "      Commission: N/A")
        print()
    
    print(f"📦 Campaign Products (first 3):")
    for i, product in enumerate(campaign_products[:3], 1):
        print(f"   {i}. Product ID: {product.product_id}")
        print(f"      Name: {product.name}")
        print(f"      Campaign ID: {product.campaign_id}")
        print(f"      Commission: {product.total_commission_rate/100:.2f}%" if product.total_commission_rate else "      Commission: N/A")
        print()
    
    # Look for potential matches
    print(f"🔍 Looking for potential matches...")
    potential_matches = []
    
    for sample_app in sample_apps[:5]:  # Check first 5 sample apps
        matching_products = campaign_products.filter(product_id=sample_app.sample_product_id)
        if matching_products.exists():
            for product in matching_products:
                potential_matches.append((sample_app, product))
    
    print(f"   Found {len(potential_matches)} potential matches")
    
    if len(potential_matches) == 0:
        print("   ❌ No potential matches found - product IDs don't overlap")
        return
    
    # Show potential matches
    print(f"\n🎯 Potential Matches:")
    for i, (sample_app, campaign_product) in enumerate(potential_matches[:3], 1):
        sample_commission = sample_app.commission_rate / 100 if sample_app.commission_rate else 0
        campaign_commission = campaign_product.total_commission_rate / 100 if campaign_product.total_commission_rate else 0
        improvement = campaign_commission - sample_commission
        
        print(f"   {i}. {sample_app.creator} | {sample_app.sample_product_id}")
        print(f"      Sample: {sample_commission:.2f}% | Campaign: {campaign_commission:.2f}% | Improvement: +{improvement:.2f}%")
        print(f"      Product: {campaign_product.name[:50]}")
        print()
    
    # Test the matching service with a small limit
    print(f"🧪 Testing matching service with limit=3...")
    
    try:
        matching_service = SampleProductMatchingService()
        result = matching_service.match_new_sample_applications(limit=3)
        
        print(f"✅ Matching completed:")
        print(f"   📊 Sample apps processed: {result['total_sample_apps']}")
        print(f"   🎯 Matches found: {result['matches_found']}")
        print(f"   ✅ New matches created: {result['matches_created']}")
        print(f"   🔄 Existing matches updated: {result['matches_updated']}")
        print(f"   ❌ No matches: {result['no_matches']}")
        print(f"   🚨 Errors: {len(result['errors'])}")
        
        if result['errors']:
            print(f"\n🚨 Errors encountered:")
            for i, error in enumerate(result['errors'][:5], 1):
                print(f"   {i}. {error}")
            if len(result['errors']) > 5:
                print(f"   ... and {len(result['errors']) - 5} more errors")
        
        # Check if any matches were actually created
        final_matches = SampleProductMatch.objects.all()
        print(f"\n📊 Final match count: {final_matches.count()}")
        
        if final_matches.count() > existing_matches.count():
            new_matches = final_matches.count() - existing_matches.count()
            print(f"   ✅ {new_matches} new matches created!")
            
            # Show the new matches
            latest_matches = final_matches.order_by('-created_at')[:3]
            print(f"\n🎯 Latest Matches:")
            for match in latest_matches:
                sample_rate = match.sample_commission_rate / 100 if match.sample_commission_rate else 0
                campaign_rate = match.campaign_total_commission_rate / 100 if match.campaign_total_commission_rate else 0
                improvement = campaign_rate - sample_rate
                
                print(f"   • {match.creator} | {match.product_id}")
                print(f"     Sample: {sample_rate:.2f}% | Campaign: {campaign_rate:.2f}% | +{improvement:.2f}%")
                print(f"     Product: {match.product_name}")
        else:
            print(f"   ⚠️ No new matches were created")
        
    except Exception as e:
        print(f"❌ Matching service failed: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print(f"\n📋 Next Steps:")
    print(f"1. If errors occurred, check the field validation")
    print(f"2. Check Django admin: /dashboard/tiktok/sampleproductmatch/")
    print(f"3. Run full matching: python manage.py match_sample_products --verbose")

if __name__ == "__main__":
    try:
        debug_matching()
        
    except Exception as e:
        print(f"❌ Debug script failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
