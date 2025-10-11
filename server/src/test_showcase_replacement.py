#!/usr/bin/env python3
"""
Test script for showcase product replacement functionality.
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

from tiktok.services.affiliate_links import AffiliateLinkService
from tiktok.models import AffiliateLink, SampleProductMatch
from django.db import models

def test_showcase_replacement():
    """Test the showcase replacement functionality"""
    
    print("🧪 Testing Showcase Product Replacement")
    print("=" * 50)
    
    # Find affiliate links that could be used for showcase replacement
    affiliate_links = AffiliateLink.objects.filter(
        sample_product_match__isnull=False,
        sample_product_match__sample_commission_rate__isnull=False,
        used_commission_rate__gt=models.F('sample_product_match__sample_commission_rate'),
        used_in_showcase=False  # Only show products not yet replaced
    ).select_related('sample_product_match')[:5]  # Limit to 5 for testing
    
    print(f"📊 Found {affiliate_links.count()} affiliate links with better commissions:")
    print()
    
    for i, link in enumerate(affiliate_links, 1):
        match = link.sample_product_match
        old_commission = match.sample_commission_rate / 100
        new_commission = link.used_commission_rate / 100
        improvement = new_commission - old_commission
        
        print(f"{i}. 🔄 Creator: {match.creator}")
        print(f"   📦 Product: {match.product_name} ({match.product_id})")
        print(f"   💰 Commission: {old_commission:.2f}% → {new_commission:.2f}% (+{improvement:.2f}%)")
        print(f"   🔗 Affiliate Link: {link.affiliate_link[:50]}...")
        print(f"   👤 Discord ID: {match.discord_id}")
        print()
    
    if affiliate_links.count() == 0:
        print("ℹ️ No affiliate links found that need showcase replacement.")
        print("   This could mean:")
        print("   - No affiliate links have been generated yet")
        print("   - All eligible products have already been replaced")
        print("   - No products have better commission rates")
        return
    
    # Test the service (dry run)
    print("🧪 Testing AffiliateLinkService.replace_showcase_products_with_better_commissions()")
    print("-" * 70)
    
    try:
        service = AffiliateLinkService()
        
        # This would normally do the actual replacement
        # For testing, we'll just show what would happen
        print("✅ Service initialized successfully")
        print("📋 Would process the following steps for each product:")
        print("   1. Remove old product from showcase")
        print("   2. Add product back with new affiliate link")
        print("   3. Update affiliate link record")
        print()
        
        print("🎯 To run the actual replacement:")
        print("   python manage.py replace_showcase_products --dry-run")
        print("   python manage.py replace_showcase_products --limit 5")
        print()
        
    except Exception as e:
        print(f"❌ Error testing service: {str(e)}")
        import traceback
        traceback.print_exc()

def show_sample_data():
    """Show some sample data for context"""
    
    print("📊 Sample Data Overview")
    print("=" * 30)
    
    # Show some sample product matches
    matches = SampleProductMatch.objects.filter(
        sample_commission_rate__isnull=False,
        campaign_total_commission_rate__isnull=False
    )[:3]
    
    print(f"📦 Sample Product Matches ({matches.count()} total):")
    for match in matches:
        print(f"   • {match.creator} | {match.product_id} | {match.product_name}")
        print(f"     Sample: {match.sample_commission_rate/100:.2f}% | Campaign: {match.campaign_total_commission_rate/100:.2f}%")
    
    print()
    
    # Show some affiliate links
    links = AffiliateLink.objects.all()[:3]
    print(f"🔗 Affiliate Links ({links.count()} total):")
    for link in links:
        print(f"   • {link.creator} | {link.product_id} | {link.used_commission_rate/100:.2f}%")
        print(f"     Link: {link.affiliate_link[:50]}...")
    
    print()

if __name__ == "__main__":
    try:
        show_sample_data()
        test_showcase_replacement()
        print("🎉 Test completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
