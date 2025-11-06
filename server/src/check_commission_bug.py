#!/usr/bin/env python
"""
Check Commission Rate Bug

Quick script to check the commission rate discrepancy for the specific case.
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')
django.setup()

from tiktok.tables.showcase_products import ShowcaseProduct
from tiktok.tables.sample_product_matches import SampleProductMatch

# Test case data
discord_id = "712070762927751178"
product_id = "1729439279744914098"

print("🔍 Commission Rate Bug Check")
print("=" * 40)
print(f"Discord ID: {discord_id}")
print(f"Product ID: {product_id}")

# Check ShowcaseProduct table
print(f"\n📊 ShowcaseProduct table:")
try:
    showcase_product = ShowcaseProduct.objects.get(
        discord_id=discord_id,
        product_id=product_id
    )
    print(f"✅ Found showcase product")
    print(f"   Commission rate: {showcase_product.commission_rate} ({showcase_product.commission_rate/100:.2f}%)")
except ShowcaseProduct.DoesNotExist:
    print(f"❌ No showcase product found")
except Exception as e:
    print(f"❌ Error: {e}")

# Check SampleProductMatch table
print(f"\n📊 SampleProductMatch table:")
try:
    sample_matches = SampleProductMatch.objects.filter(
        discord_id=discord_id,
        product_id=product_id
    )
    
    if sample_matches.exists():
        for i, match in enumerate(sample_matches):
            print(f"✅ Found sample match #{i+1}")
            print(f"   Sample commission rate: {match.sample_commission_rate} ({match.sample_commission_rate/100:.2f}%)")
            print(f"   Campaign commission rate: {match.campaign_total_commission_rate} ({match.campaign_total_commission_rate/100:.2f}%)")
    else:
        print(f"❌ No sample product matches found")
        
except Exception as e:
    print(f"❌ Error: {e}")

print(f"\n✅ Check complete!")
