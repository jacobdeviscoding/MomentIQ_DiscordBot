#!/usr/bin/env python3
"""
Test script to verify the commission rate calculation bug fix.

This script tests the critical bug where calculated commission rates
could exceed partner commission rates due to rounding.

Bug Example:
- Open commission rate: 19.5%
- Partner commission rate: 19.5%
- Formula: (19.5 - 19.5) * 0.75 + 19.5 = 19.5
- math.ceil(19.5) = 20 (BUG: exceeds partner rate!)
- Fixed: min(20, 19.5) = 19.5 ✅
"""

import math
import sys
import os

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
import django
django.setup()

from tiktok.tables.campaign_products import CampaignProduct


def calculate_commission_rate_old_buggy(partner_rate: int, open_collab_rate: int, multiplier: float = 0.75) -> int:
    """OLD BUGGY VERSION - for comparison"""
    if not partner_rate or not open_collab_rate:
        return None
        
    # Convert to percentage values
    open_rate = open_collab_rate / 100
    partner_rate_pct = partner_rate / 100
    
    if open_rate > partner_rate_pct:
        return partner_rate
        
    # Apply the formula: (partner - open) * multiplier + open
    calculated_rate = (partner_rate_pct - open_rate) * multiplier + open_rate
    
    # OLD BUG: This could exceed partner rate due to rounding
    rounded_rate = math.ceil(calculated_rate)
    return int(rounded_rate * 100)


def calculate_commission_rate_fixed(partner_rate: int, open_collab_rate: int, multiplier: float = 0.75) -> int:
    """FIXED VERSION - ensures calculated rate never exceeds partner rate"""
    if not partner_rate or not open_collab_rate:
        return None
        
    # Convert to percentage values
    open_rate = open_collab_rate / 100
    partner_rate_pct = partner_rate / 100
    
    if open_rate > partner_rate_pct:
        return partner_rate
        
    # Apply the formula: (partner - open) * multiplier + open
    calculated_rate = (partner_rate_pct - open_rate) * multiplier + open_rate
    
    # Round up and convert back to integer format
    rounded_rate = math.ceil(calculated_rate)
    
    # CRITICAL FIX: Ensure calculated rate never exceeds partner rate
    if rounded_rate > partner_rate_pct:
        rounded_rate = partner_rate_pct
        
    return int(rounded_rate * 100)


def test_commission_rate_bug_fix():
    """Test the commission rate calculation bug fix."""
    
    print("🐛 Testing Commission Rate Calculation Bug Fix")
    print("=" * 60)
    
    # Test cases that demonstrate the bug
    test_cases = [
        # (partner_rate, open_collab_rate, description)
        (1950, 1950, "Critical Bug Case: Both rates 19.5% (should not exceed 19.5%)"),
        (2050, 2050, "Edge Case: Both rates 20.5% (should not exceed 20.5%)"),
        (1975, 1975, "Edge Case: Both rates 19.75% (should not exceed 19.75%)"),
        (2000, 1950, "Normal Case: Partner 20%, Open 19.5% (should work normally)"),
        (2500, 2000, "Normal Case: Partner 25%, Open 20% (should work normally)"),
        (1500, 1500, "Equal Case: Both 15% (should equal 15%)"),
    ]
    
    bugs_found = 0
    bugs_fixed = 0
    
    for partner_rate, open_collab_rate, description in test_cases:
        print(f"\n📊 {description}")
        print(f"   Input: Partner={partner_rate/100:.2f}%, Open={open_collab_rate/100:.2f}%")
        
        # Test old buggy version
        old_result = calculate_commission_rate_old_buggy(partner_rate, open_collab_rate)
        
        # Test fixed version
        fixed_result = calculate_commission_rate_fixed(partner_rate, open_collab_rate)
        
        # Test model method (should use fixed version)
        test_product = CampaignProduct(
            partner_commission_rate=partner_rate,
            open_collaboration_commission_rate=open_collab_rate
        )
        model_result = test_product.calculate_commission_rate()
        
        print(f"   Old (buggy): {old_result/100:.2f}%")
        print(f"   Fixed: {fixed_result/100:.2f}%")
        print(f"   Model: {model_result/100:.2f}%")
        
        # Check if old version had the bug
        partner_rate_pct = partner_rate / 100
        if old_result > partner_rate:
            print(f"   🐛 BUG DETECTED: Old version {old_result/100:.2f}% > Partner rate {partner_rate_pct:.2f}%")
            bugs_found += 1
            
            # Check if fixed version resolves it
            if fixed_result <= partner_rate:
                print(f"   ✅ BUG FIXED: Fixed version {fixed_result/100:.2f}% <= Partner rate {partner_rate_pct:.2f}%")
                bugs_fixed += 1
            else:
                print(f"   ❌ BUG NOT FIXED: Fixed version still {fixed_result/100:.2f}% > Partner rate {partner_rate_pct:.2f}%")
        else:
            print(f"   ✅ No bug: Old version {old_result/100:.2f}% <= Partner rate {partner_rate_pct:.2f}%")
        
        # Verify model method matches fixed version
        if model_result == fixed_result:
            print(f"   ✅ Model method matches fixed version")
        else:
            print(f"   ❌ Model method {model_result/100:.2f}% != Fixed version {fixed_result/100:.2f}%")
    
    print("\n" + "=" * 60)
    print(f"🎯 Bug Fix Summary:")
    print(f"   🐛 Bugs found in old version: {bugs_found}")
    print(f"   ✅ Bugs fixed in new version: {bugs_fixed}")
    
    if bugs_fixed == bugs_found and bugs_found > 0:
        print(f"   🎉 ALL BUGS SUCCESSFULLY FIXED!")
    elif bugs_found == 0:
        print(f"   ℹ️  No bugs detected in test cases")
    else:
        print(f"   ⚠️  Some bugs may not be fully fixed")
    
    return bugs_found, bugs_fixed


if __name__ == "__main__":
    test_commission_rate_bug_fix()
