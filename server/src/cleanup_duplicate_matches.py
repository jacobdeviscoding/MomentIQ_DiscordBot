#!/usr/bin/env python
"""
Script to clean up duplicate SampleProductMatch records.
This will remove duplicate matches for the same product, keeping only the one with highest commission rate.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.services.sample_product_matching import SampleProductMatchingService
from tiktok.models import SampleProductMatch
from django.db.models import Count

def show_duplicate_stats():
    """Show statistics about duplicate matches before cleanup."""
    print("🔍 Analyzing duplicate matches...")
    
    # Find products that have multiple matches for the same creator
    duplicates_query = SampleProductMatch.objects.values(
        'creator', 'product_id'
    ).annotate(
        count=Count('id')
    ).filter(count__gt=1)
    
    duplicates = list(duplicates_query)
    
    if not duplicates:
        print("✅ No duplicate matches found")
        return
    
    print(f"📊 Found {len(duplicates)} groups of duplicate matches:")
    
    total_duplicates = 0
    for duplicate_group in duplicates[:10]:  # Show first 10
        creator = duplicate_group['creator']
        product_id = duplicate_group['product_id']
        count = duplicate_group['count']
        total_duplicates += count
        
        # Get the matches to show commission rates
        matches = SampleProductMatch.objects.filter(
            creator=creator,
            product_id=product_id
        ).order_by('-campaign_total_commission_rate')
        
        print(f"  👤 {creator} - Product {product_id}: {count} matches")
        for match in matches:
            commission = match.campaign_total_commission_rate or 0
            print(f"    💰 {commission/100:.2f}% commission (Campaign: {match.campaign_id})")
    
    if len(duplicates) > 10:
        print(f"  ... and {len(duplicates) - 10} more groups")
    
    print(f"\n📈 Total duplicate records: {total_duplicates}")
    print(f"📈 Records that will be kept: {len(duplicates)}")
    print(f"📈 Records that will be removed: {total_duplicates - len(duplicates)}")

def main():
    print("🧹 Duplicate Sample Product Match Cleanup")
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
    service = SampleProductMatchingService()
    result = service.cleanup_duplicate_matches()
    
    print("\n✅ Cleanup completed!")
    print(f"📊 Results:")
    print(f"  - Duplicate groups processed: {result['duplicate_groups']}")
    print(f"  - Records kept: {result['records_kept']}")
    print(f"  - Records removed: {result['records_removed']}")
    
    if result['errors']:
        print(f"  - Errors: {len(result['errors'])}")
        for error in result['errors']:
            print(f"    ❌ {error}")
    
    print("\n🎉 Duplicate cleanup finished!")

if __name__ == "__main__":
    main()
