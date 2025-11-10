#!/usr/bin/env python3
"""
Check the current blacklist status for problematic campaigns
"""

import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from tiktok.services.campaign_products import CampaignProductService
from tiktok.models import Campaign


def main():
    """Check blacklist status."""
    print("🔍 Campaign Blacklist Status")
    print("=" * 40)
    
    service = CampaignProductService()
    problematic = service.PROBLEMATIC_CAMPAIGNS
    
    print(f"📋 Total campaigns in blacklist: {len(problematic)}")
    
    if problematic:
        print(f"\n🚫 Blacklisted campaigns:")
        for campaign_id, failure_count in problematic.items():
            try:
                campaign = Campaign.objects.get(campaign_id=campaign_id)
                name = campaign.name[:50] + "..." if len(campaign.name) > 50 else campaign.name
                print(f"   • {campaign_id}: {failure_count} failure(s) - {name}")
            except Campaign.DoesNotExist:
                print(f"   • {campaign_id}: {failure_count} failure(s) - [Campaign not in DB]")
    
    print(f"\n🔧 Behavior:")
    print(f"   • Campaigns with 1-2 failures: Use small page sizes (5 items/page)")
    print(f"   • Campaigns with 3+ failures: Skipped entirely")
    print(f"   • Successful small-page sync: Removed from blacklist")
    
    print(f"\n🎯 Expected next sync result:")
    print(f"   • {len(problematic)} campaigns will use small page sizes")
    print(f"   • Should reduce 504 timeout errors significantly")
    print(f"   • Success rate should improve from 96.9% to ~99%+")


if __name__ == '__main__':
    main()
