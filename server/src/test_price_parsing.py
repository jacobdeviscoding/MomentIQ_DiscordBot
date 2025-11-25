#!/usr/bin/env python
"""
Quick test for the fixed price parsing logic
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from decimal import Decimal

def test_price_parsing():
    """Test the fixed price parsing logic"""
    
    print("🧪 Testing Fixed Price Parsing Logic")
    print("=" * 50)
    
    # Test cases based on the actual data format
    test_prices = [
        'USD 25.18',
        'USD 10.17', 
        'USD 24.86',
        '$19.99',
        '€15.50',
        '£12.99',
        'CAD 30.00',
        'AUD 45.75',
        '1,234.56',
        ' USD 99.99 ',
        '',
        None,
        'invalid',
        'USD abc',
        'USD -5.00',
        'USD 99999.99'
    ]
    
    successful_parses = 0
    failed_parses = 0
    
    for price_input in test_prices:
        print(f"\nTesting: '{price_input}'")
        
        if not price_input:
            print(f"   Status: ❌ Empty/None price")
            failed_parses += 1
            continue
            
        try:
            # Apply the same logic as in the fixed method
            price_str = str(price_input).strip()
            
            # Remove common currency symbols and prefixes
            price_str = price_str.replace('$', '').replace('€', '').replace('£', '')
            price_str = price_str.replace('USD', '').replace('EUR', '').replace('GBP', '')
            price_str = price_str.replace('CAD', '').replace('AUD', '').replace('JPY', '')
            price_str = price_str.replace(',', '').replace(' ', '').strip()
            
            print(f"   Cleaned: '{price_str}'")
            
            if not price_str:
                print(f"   Status: ❌ Empty after cleaning")
                failed_parses += 1
                continue
            
            # Try to convert to Decimal
            price = Decimal(price_str)
            
            # Sanity check
            if price < 0 or price > 10000:
                print(f"   Parsed: ${price}")
                print(f"   Status: ⚠️ Suspicious value")
                failed_parses += 1
            else:
                print(f"   Parsed: ${price}")
                print(f"   Status: ✅ Valid")
                successful_parses += 1
                
        except Exception as e:
            print(f"   Status: ❌ Parse error: {e}")
            failed_parses += 1
    
    print(f"\n📊 Test Results:")
    print(f"   ✅ Successful parses: {successful_parses}")
    print(f"   ❌ Failed parses: {failed_parses}")
    print(f"   📊 Success rate: {successful_parses/(successful_parses+failed_parses)*100:.1f}%")
    
    # Test with actual showcase data
    print(f"\n🔍 Testing with Real Showcase Data:")
    print("-" * 40)
    
    from tiktok.models import ShowcaseUpdate
    from services.creator_metrics_service import CreatorMetricsService
    
    # Get some real showcase updates
    updates = ShowcaseUpdate.objects.filter(
        replacement_status='COMPLETED',
        lowest_price_formatted__isnull=False
    )[:5]
    
    if updates.exists():
        metrics_service = CreatorMetricsService()
        
        try:
            total_gmv = metrics_service.calculate_gmv_from_updates(updates)
            print(f"✅ Real data GMV calculation: ${total_gmv}")
            print(f"   Updates processed: {updates.count()}")
            if updates.count() > 0:
                print(f"   Average GMV per update: ${total_gmv / updates.count():.2f}")
        except Exception as e:
            print(f"❌ Real data GMV calculation failed: {e}")
    else:
        print("❌ No showcase updates with prices found")
    
    print(f"\n" + "=" * 50)
    print("✅ Price Parsing Test Completed!")

if __name__ == "__main__":
    test_price_parsing()
