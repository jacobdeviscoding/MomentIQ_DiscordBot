#!/usr/bin/env python3
"""
Simple test for commission rate calculation bug fix (no Django dependencies).
"""

import math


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
    
    # Test the critical bug case
    partner_rate = 1950  # 19.5%
    open_collab_rate = 1950  # 19.5%
    
    print(f"\n📊 Critical Bug Case: Both rates 19.5%")
    print(f"   Input: Partner={partner_rate/100:.2f}%, Open={open_collab_rate/100:.2f}%")
    
    # Test old buggy version
    old_result = calculate_commission_rate_old_buggy(partner_rate, open_collab_rate)
    
    # Test fixed version
    fixed_result = calculate_commission_rate_fixed(partner_rate, open_collab_rate)
    
    print(f"   Old (buggy): {old_result/100:.2f}%")
    print(f"   Fixed: {fixed_result/100:.2f}%")
    
    # Check if old version had the bug
    if old_result > partner_rate:
        print(f"   🐛 BUG DETECTED: Old version {old_result/100:.2f}% > Partner rate {partner_rate/100:.2f}%")
        
        # Check if fixed version resolves it
        if fixed_result <= partner_rate:
            print(f"   ✅ BUG FIXED: Fixed version {fixed_result/100:.2f}% <= Partner rate {partner_rate/100:.2f}%")
            return True
        else:
            print(f"   ❌ BUG NOT FIXED: Fixed version still {fixed_result/100:.2f}% > Partner rate {partner_rate/100:.2f}%")
            return False
    else:
        print(f"   ✅ No bug detected in this case")
        return True


if __name__ == "__main__":
    success = test_commission_rate_bug_fix()
    if success:
        print("\n🎉 Commission rate bug fix test PASSED!")
    else:
        print("\n❌ Commission rate bug fix test FAILED!")
