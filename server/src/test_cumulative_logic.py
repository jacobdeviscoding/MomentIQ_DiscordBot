#!/usr/bin/env python
"""
Test the cumulative logic to understand what's happening.
"""

import os
import sys
import django
from datetime import date, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

def test_cumulative_logic():
    """Test the cumulative calculation logic."""
    try:
        from tiktok.models import ShowcaseUpdate, SampleProductMatch
        
        print("🧪 Testing Cumulative Logic")
        print("=" * 40)
        
        today = date.today()
        yesterday = today - timedelta(days=1)
        
        print(f"📅 Today: {today}")
        print(f"📅 Yesterday: {yesterday}")
        
        # Test ShowcaseUpdate counts
        print(f"\n🔄 ShowcaseUpdate Analysis:")
        
        # Total count
        total_count = ShowcaseUpdate.objects.count()
        print(f"  Total records in table: {total_count}")
        
        # Yesterday's cumulative (up to yesterday)
        yesterday_cumulative = ShowcaseUpdate.objects.filter(
            created_at__date__lte=yesterday
        ).count()
        print(f"  Cumulative up to {yesterday}: {yesterday_cumulative}")
        
        # Today's cumulative (up to today) - This should be yesterday + today's new
        today_cumulative = ShowcaseUpdate.objects.filter(
            created_at__date__lte=today
        ).count()
        print(f"  Cumulative up to {today}: {today_cumulative}")
        
        # Today only (daily count)
        today_only = ShowcaseUpdate.objects.filter(
            created_at__date=today
        ).count()
        print(f"  Created today only: {today_only}")
        
        # Calculate expected growth
        expected_growth = today_cumulative - yesterday_cumulative
        print(f"  Expected growth: {expected_growth}")
        
        # Verify the math
        print(f"\n🧮 Math Verification:")
        print(f"  Yesterday cumulative: {yesterday_cumulative}")
        print(f"  + Today's new: {today_only}")
        print(f"  = Expected today cumulative: {yesterday_cumulative + today_only}")
        print(f"  Actual today cumulative: {today_cumulative}")
        print(f"  ✅ Match: {today_cumulative == yesterday_cumulative + today_only}")
        
        # Test SampleProductMatch for GMV
        print(f"\n💰 SampleProductMatch Analysis:")
        
        # Get records with prices
        matches_yesterday = SampleProductMatch.objects.filter(
            created_at__date__lte=yesterday,
            lowest_price_formatted__isnull=False
        ).exclude(lowest_price_formatted='')
        
        matches_today = SampleProductMatch.objects.filter(
            created_at__date__lte=today,
            lowest_price_formatted__isnull=False
        ).exclude(lowest_price_formatted='')
        
        print(f"  With prices up to {yesterday}: {matches_yesterday.count()}")
        print(f"  With prices up to {today}: {matches_today.count()}")
        
        # Sample some records to see the data
        print(f"\n📋 Sample ShowcaseUpdate Records:")
        recent_updates = ShowcaseUpdate.objects.order_by('-created_at')[:5]
        for update in recent_updates:
            print(f"  ID {update.id}: {update.created_at.date()} - {update.created_at}")
        
        print(f"\n📋 Sample SampleProductMatch Records:")
        recent_matches = SampleProductMatch.objects.filter(
            lowest_price_formatted__isnull=False
        ).exclude(lowest_price_formatted='').order_by('-created_at')[:3]
        
        for match in recent_matches:
            print(f"  ID {match.id}: {match.created_at.date()} - Price: {match.lowest_price_formatted}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        print(traceback.format_exc())
        return False

if __name__ == "__main__":
    success = test_cumulative_logic()
    sys.exit(0 if success else 1)
