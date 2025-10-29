#!/usr/bin/env python
"""
Script to update existing SampleProductMatch records with lowest_price_formatted field.
This will populate the new field with formatted prices from the campaign products.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.models import SampleProductMatch, CampaignProduct
from django.db import transaction

def update_formatted_prices():
    """Update existing SampleProductMatch records with formatted prices."""
    print("🔄 Updating existing SampleProductMatch records with formatted prices...")
    
    # Get all matches that don't have formatted price yet
    matches_to_update = SampleProductMatch.objects.filter(
        lowest_price_formatted__isnull=True
    ).select_related('campaign_product_record')
    
    total_matches = matches_to_update.count()
    
    if total_matches == 0:
        print("✅ All matches already have formatted prices")
        return
    
    print(f"📊 Found {total_matches} matches to update")
    
    updated_count = 0
    error_count = 0
    
    with transaction.atomic():
        for i, match in enumerate(matches_to_update, 1):
            try:
                # Try to get formatted price from related campaign product
                formatted_price = None
                
                if match.campaign_product_record:
                    # Use the related campaign product
                    formatted_price = match.campaign_product_record.lowest_price_formatted
                else:
                    # Fallback: find campaign product by product_id and campaign_id
                    try:
                        campaign_product = CampaignProduct.objects.get(
                            product_id=match.product_id,
                            campaign_id=match.campaign_id
                        )
                        formatted_price = campaign_product.lowest_price_formatted
                    except CampaignProduct.DoesNotExist:
                        # If no campaign product found, create formatted price from amount and currency
                        if match.lowest_price_amount and match.lowest_price_currency:
                            formatted_price = f"{match.lowest_price_currency} {match.lowest_price_amount}"
                
                # Update the match with formatted price
                if formatted_price:
                    match.lowest_price_formatted = formatted_price
                    match.save(update_fields=['lowest_price_formatted'])
                    updated_count += 1
                    
                    if i % 100 == 0:  # Progress update every 100 records
                        print(f"📈 Progress: {i}/{total_matches} ({(i/total_matches)*100:.1f}%)")
                
            except Exception as e:
                print(f"❌ Error updating match {match.id}: {str(e)}")
                error_count += 1
    
    print(f"\n✅ Update completed!")
    print(f"📊 Results:")
    print(f"  - Total matches processed: {total_matches}")
    print(f"  - Successfully updated: {updated_count}")
    print(f"  - Errors: {error_count}")
    
    # Show some examples
    print(f"\n📋 Sample updated records:")
    sample_matches = SampleProductMatch.objects.filter(
        lowest_price_formatted__isnull=False
    )[:5]
    
    for match in sample_matches:
        print(f"  👤 {match.creator} - {match.product_name[:30]}... - {match.lowest_price_formatted}")

def main():
    print("💰 SampleProductMatch Formatted Price Update")
    print("=" * 50)
    
    # Ask for confirmation
    print("❓ Do you want to update existing records with formatted prices? (y/N): ", end="")
    response = input().strip().lower()
    
    if response != 'y':
        print("❌ Update cancelled")
        return
    
    # Run update
    print("\n🚀 Starting update...")
    update_formatted_prices()
    
    print("\n🎉 Formatted price update finished!")

if __name__ == "__main__":
    main()
