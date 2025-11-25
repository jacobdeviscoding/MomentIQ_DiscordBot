#!/usr/bin/env python
"""
Debug script to examine showcase update data and identify GMV parsing issues
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.models import ShowcaseUpdate
from decimal import Decimal

def debug_showcase_data():
    """Debug showcase update data to identify GMV parsing issues"""
    
    print("🔍 Debugging Showcase Update Data")
    print("=" * 50)
    
    # Get sample showcase updates
    updates = ShowcaseUpdate.objects.filter(
        replacement_status='COMPLETED'
    )[:20]
    
    print(f"📊 Examining {updates.count()} completed showcase updates...")
    
    if not updates.exists():
        print("❌ No completed showcase updates found!")
        return
    
    print(f"\n📋 Sample Data Analysis:")
    print("-" * 40)
    
    valid_prices = 0
    invalid_prices = 0
    empty_prices = 0
    
    for i, update in enumerate(updates, 1):
        print(f"\n{i}. Update ID: {update.id}")
        print(f"   Creator: {update.creator}")
        print(f"   Discord ID: {update.discord_id}")
        print(f"   Product: {update.product_name[:50]}...")
        print(f"   Raw Price: '{update.lowest_price_formatted}'")
        print(f"   Price Type: {type(update.lowest_price_formatted)}")
        
        # Test price parsing
        if not update.lowest_price_formatted:
            print(f"   Status: ❌ Empty/None price")
            empty_prices += 1
        else:
            try:
                # Clean the price string
                price_str = str(update.lowest_price_formatted).strip()
                price_str = price_str.replace('$', '').replace('€', '').replace('£', '')
                price_str = price_str.replace(',', '').replace(' ', '')
                
                print(f"   Cleaned: '{price_str}'")
                
                if not price_str:
                    print(f"   Status: ❌ Empty after cleaning")
                    empty_prices += 1
                else:
                    price = Decimal(price_str)
                    print(f"   Parsed: ${price}")
                    
                    if price < 0 or price > 10000:
                        print(f"   Status: ⚠️ Suspicious value")
                        invalid_prices += 1
                    else:
                        print(f"   Status: ✅ Valid")
                        valid_prices += 1
                        
            except Exception as e:
                print(f"   Status: ❌ Parse error: {e}")
                invalid_prices += 1
    
    print(f"\n📊 Summary:")
    print(f"   ✅ Valid prices: {valid_prices}")
    print(f"   ❌ Invalid prices: {invalid_prices}")
    print(f"   📭 Empty prices: {empty_prices}")
    
    # Check unique price formats
    print(f"\n🔍 Unique Price Formats (first 20):")
    print("-" * 40)
    
    unique_prices = ShowcaseUpdate.objects.filter(
        replacement_status='COMPLETED',
        lowest_price_formatted__isnull=False
    ).values_list('lowest_price_formatted', flat=True).distinct()[:20]
    
    for price in unique_prices:
        print(f"   '{price}' (type: {type(price)})")
    
    # Test the fixed GMV calculation
    print(f"\n🧪 Testing Fixed GMV Calculation:")
    print("-" * 40)
    
    from services.creator_metrics_service import CreatorMetricsService
    
    metrics_service = CreatorMetricsService()
    test_updates = ShowcaseUpdate.objects.filter(
        replacement_status='COMPLETED',
        remove_api_success=True,
        add_api_success=True
    )[:10]
    
    try:
        total_gmv = metrics_service.calculate_gmv_from_updates(test_updates)
        print(f"✅ GMV calculation successful: ${total_gmv}")
        print(f"   Updates processed: {test_updates.count()}")
        print(f"   Average GMV per update: ${total_gmv / test_updates.count() if test_updates.count() > 0 else 0}")
    except Exception as e:
        print(f"❌ GMV calculation failed: {e}")
    
    print(f"\n" + "=" * 50)
    print("✅ Showcase Data Debug Completed!")

if __name__ == "__main__":
    debug_showcase_data()
