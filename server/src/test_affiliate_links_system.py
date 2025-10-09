#!/usr/bin/env python3
"""
Test script to verify the affiliate links system works correctly.
"""

import os
import sys
import django
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

try:
    django.setup()
    print("✅ Django setup successful")
    
    # Test imports
    print("\n🧪 Testing AffiliateLink model imports...")
    from tiktok.models import AffiliateLink, SampleProductMatch
    from tiktok.services.affiliate_links import AffiliateLinkService
    from integration.tiktok import PartnerAPI
    print("✅ All imports successful")
    
    # Test model fields
    print("\n📊 AffiliateLink model fields:")
    for field in AffiliateLink._meta.fields:
        print(f"  - {field.name}: {field.__class__.__name__}")
    
    # Test model properties
    print("\n🔧 Testing model properties...")
    # Create a test instance (without saving to DB)
    test_link = AffiliateLink(
        product_id="test_product_123",
        campaign_id="test_campaign_456",
        creator="test_creator",
        discord_id="123456789",
        sample_commission_rate=1500,  # 15.00%
        campaign_commission_rate=2200,  # 22.00%
        used_commission_rate=2200,  # Used the higher rate
        affiliate_link="https://tiktok.com/test-affiliate-link",
        link_id="link_123",
        product_name="Test Product Name",
        shop_name="Test Shop",
        category_name="Test Category",
        lowest_price_amount="10.99",
        lowest_price_currency="USD",
        highest_price_amount="15.99",
        highest_price_currency="USD",
        usage_count=5
    )
    
    print(f"  - sample_commission_percentage: {test_link.sample_commission_percentage}")
    print(f"  - campaign_commission_percentage: {test_link.campaign_commission_percentage}")
    print(f"  - used_commission_percentage: {test_link.used_commission_percentage}")
    print(f"  - commission_improvement: {test_link.commission_improvement}")
    print(f"  - lowest_price_formatted: {test_link.lowest_price_formatted}")
    print(f"  - highest_price_formatted: {test_link.highest_price_formatted}")
    print(f"  - is_active: {test_link.is_active}")
    
    # Test service methods exist
    print("\n🧪 Testing AffiliateLinkService methods...")
    service = AffiliateLinkService()
    service_methods = [
        'generate_links_for_better_commissions',
        'get_links_by_creator',
        'get_links_by_discord_id',
        'get_active_links',
        'get_links_by_shop',
        'get_high_commission_links',
        'get_link_statistics',
        'cleanup_old_links',
        'mark_link_as_used',
        'deactivate_links_for_creator'
    ]
    
    for method_name in service_methods:
        if hasattr(service, method_name):
            print(f"  ✅ {method_name} method exists")
        else:
            print(f"  ❌ {method_name} method NOT FOUND")
    
    # Test PartnerAPI method exists
    print("\n🧪 Testing PartnerAPI.generate_affiliate_link method...")
    partner_api = PartnerAPI()
    if hasattr(partner_api, 'generate_affiliate_link'):
        print("✅ generate_affiliate_link method exists in PartnerAPI")
    else:
        print("❌ generate_affiliate_link method NOT FOUND in PartnerAPI")
    
    # Test management command exists
    print("\n🧪 Testing Django management command...")
    from django.core.management import get_commands
    commands = get_commands()
    
    if 'generate_affiliate_links' in commands:
        print("✅ generate_affiliate_links management command found")
    else:
        print("❌ generate_affiliate_links management command NOT FOUND")
    
    # Check database table info
    print("\n📋 Database table information:")
    print(f"  - Table name: {AffiliateLink._meta.db_table}")
    print(f"  - Unique constraints: {[str(constraint) for constraint in AffiliateLink._meta.constraints]}")
    print(f"  - Indexes: {len(AffiliateLink._meta.indexes)} custom indexes")
    
    # Check database status
    print("\n📊 Database status:")
    try:
        match_count = SampleProductMatch.objects.count()
        link_count = AffiliateLink.objects.count()
        
        print(f"  - Sample product matches: {match_count}")
        print(f"  - Affiliate links: {link_count}")
        
        if match_count > 0:
            # Check for matches with better campaign commissions
            from django.db import models
            better_commission_matches = SampleProductMatch.objects.filter(
                sample_commission_rate__isnull=False,
                campaign_total_commission_rate__isnull=False,
                campaign_total_commission_rate__gt=models.F('sample_commission_rate'),
                match_status='ACTIVE'
            )
            
            eligible_count = better_commission_matches.count()
            print(f"  - Matches with better campaign commissions: {eligible_count}")
            
            if eligible_count > 0:
                print("✅ Ready for affiliate link generation!")
                
                # Show sample eligible matches
                sample_matches = list(better_commission_matches[:3])
                print("📋 Sample eligible matches:")
                for match in sample_matches:
                    sample_rate = match.sample_commission_rate / 100
                    campaign_rate = match.campaign_total_commission_rate / 100
                    improvement = campaign_rate - sample_rate
                    print(f"  - {match.creator}: {sample_rate:.2f}% → {campaign_rate:.2f}% (+{improvement:.2f}%)")
                
                # Check if any already have affiliate links
                existing_links = AffiliateLink.objects.filter(
                    sample_product_match__in=sample_matches
                ).count()
                print(f"  - Existing affiliate links for these matches: {existing_links}")
                
            else:
                print("⚠️ No matches found with better campaign commissions")
                print("   This means sample commission rates are already optimal")
        else:
            print("⚠️ No sample product matches in database")
            print("   Run: python manage.py match_sample_products")
            
    except Exception as db_error:
        print(f"⚠️ Database check failed (migrations may not be applied): {db_error}")
    
    # Test service statistics (if links exist)
    print("\n📊 Testing service statistics...")
    try:
        stats = service.get_link_statistics()
        print("✅ Statistics method works:")
        for key, value in stats.items():
            if isinstance(value, float) and value:
                print(f"  - {key}: {value:.2f}")
            else:
                print(f"  - {key}: {value}")
    except Exception as stats_error:
        print(f"⚠️ Statistics test failed: {stats_error}")
    
    print("\n🎉 Affiliate links system test completed!")
    print("\n📋 System Information:")
    print("  Purpose: Generate affiliate links when campaign commission > sample commission")
    print("  Trigger: Automatic during matching OR manual batch processing")
    print("  Benefit: Creators get higher commission rates automatically")
    
    print("\n📝 Usage Steps:")
    print("1. Apply migration: python manage.py migrate tiktok 0016_add_affiliate_link_model")
    print("2. Ensure sample product matches exist with commission rate differences")
    print("3. Test generation: python manage.py generate_affiliate_links --dry-run --verbose")
    print("4. Run actual generation: python manage.py generate_affiliate_links --verbose")
    print("5. Check results: /admin/ -> TikTok -> Affiliate links")
    print("6. Share better commission links with creators")
    
    print("\n🔄 Integration Points:")
    print("- Automatic: Links generated during sample product matching")
    print("- Manual: Use management command for batch processing")
    print("- Notifications: Send better commission links to creators")
    print("- Analytics: Track usage and commission improvements")
    
    print("\n💰 Commission Logic:")
    print("- Compare sample_commission_rate vs campaign_total_commission_rate")
    print("- If campaign > sample: Generate affiliate link with campaign rate")
    print("- Store improvement amount for tracking")
    print("- Prevent duplicate links with unique constraints")
    
except Exception as e:
    print(f"❌ Test failed: {e}")
    import traceback
    traceback.print_exc()
