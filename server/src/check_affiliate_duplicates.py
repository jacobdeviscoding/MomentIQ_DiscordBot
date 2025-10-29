#!/usr/bin/env python
"""
Quick script to check for duplicate affiliate links in the database.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.models import AffiliateLink
from django.db.models import Count

def check_duplicates():
    """Check for duplicate affiliate links."""
    print("🔍 Checking for duplicate affiliate links...")
    
    # Get total count
    total_links = AffiliateLink.objects.count()
    active_links = AffiliateLink.objects.filter(link_status='ACTIVE').count()
    
    print(f"📊 Total affiliate links: {total_links}")
    print(f"📊 Active affiliate links: {active_links}")
    
    # Find duplicates
    duplicates_query = AffiliateLink.objects.values(
        'creator', 'product_id'
    ).annotate(
        count=Count('id')
    ).filter(count__gt=1, link_status='ACTIVE')
    
    duplicates = list(duplicates_query)
    
    if not duplicates:
        print("✅ No duplicate affiliate links found")
        return
    
    print(f"\n🔍 Found {len(duplicates)} groups of duplicate affiliate links:")
    
    for duplicate_group in duplicates:
        creator = duplicate_group['creator']
        product_id = duplicate_group['product_id']
        count = duplicate_group['count']
        
        print(f"\n👤 {creator} - Product {product_id}: {count} links")
        
        # Get the actual links
        links = AffiliateLink.objects.filter(
            creator=creator,
            product_id=product_id,
            link_status='ACTIVE'
        ).order_by('-used_commission_rate', '-generated_at')
        
        for i, link in enumerate(links, 1):
            commission = link.used_commission_rate or 0
            print(f"  {i}. ID: {link.id} | {commission/100:.2f}% | Campaign: {link.campaign_id} | {link.product_name[:40]}...")
            print(f"     Generated: {link.generated_at} | Link: {link.affiliate_link[:50]}...")

if __name__ == "__main__":
    check_duplicates()
