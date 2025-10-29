#!/usr/bin/env python
"""
Script to clean up duplicate AffiliateLink records.
This will remove duplicate affiliate links for the same product, keeping only the one with highest commission rate.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.services.affiliate_links import AffiliateLinkService
from tiktok.models import AffiliateLink
from django.db.models import Count

def show_duplicate_stats():
    """Show statistics about duplicate affiliate links before cleanup."""
    print("🔍 Analyzing duplicate affiliate links...")
    
    # Find products that have multiple affiliate links for the same creator
    duplicates_query = AffiliateLink.objects.values(
        'creator', 'product_id'
    ).annotate(
        count=Count('id')
    ).filter(count__gt=1, link_status='ACTIVE')
    
    duplicates = list(duplicates_query)
    
    if not duplicates:
        print("✅ No duplicate affiliate links found")
        return
    
    print(f"📊 Found {len(duplicates)} groups of duplicate affiliate links:")
    
    total_duplicates = 0
    for duplicate_group in duplicates[:10]:  # Show first 10
        creator = duplicate_group['creator']
        product_id = duplicate_group['product_id']
        count = duplicate_group['count']
        total_duplicates += count
        
        # Get the affiliate links to show commission rates
        links = AffiliateLink.objects.filter(
            creator=creator,
            product_id=product_id,
            link_status='ACTIVE'
        ).order_by('-used_commission_rate')
        
        print(f"  👤 {creator} - Product {product_id}: {count} affiliate links")
        for link in links:
            commission = link.used_commission_rate or 0
            print(f"    💰 {commission/100:.2f}% commission (Campaign: {link.campaign_id}) - {link.product_name[:30]}...")
    
    if len(duplicates) > 10:
        print(f"  ... and {len(duplicates) - 10} more groups")
    
    print(f"\n📈 Total duplicate affiliate links: {total_duplicates}")
    print(f"📈 Links that will be kept: {len(duplicates)}")
    print(f"📈 Links that will be removed: {total_duplicates - len(duplicates)}")

def main():
    print("🧹 Duplicate Affiliate Links Cleanup")
    print("=" * 50)
    
    # Show current state
    show_duplicate_stats()
    
    # Ask for confirmation
    print("\n❓ Do you want to proceed with cleanup? (y/N): ", end="")
    response = input().strip().lower()
    
    if response != 'y':
        print("❌ Cleanup cancelled")
        return
    
    # Run cleanup
    print("\n🚀 Starting cleanup...")
    service = AffiliateLinkService()
    result = service.cleanup_duplicate_affiliate_links()
    
    print("\n✅ Cleanup completed!")
    print(f"📊 Results:")
    print(f"  - Duplicate groups processed: {result['duplicate_groups']}")
    print(f"  - Records kept: {result['records_kept']}")
    print(f"  - Records removed: {result['records_removed']}")
    
    if result['errors']:
        print(f"  - Errors: {len(result['errors'])}")
        for error in result['errors']:
            print(f"    ❌ {error}")
    
    print("\n🎉 Duplicate affiliate links cleanup finished!")

if __name__ == "__main__":
    main()
