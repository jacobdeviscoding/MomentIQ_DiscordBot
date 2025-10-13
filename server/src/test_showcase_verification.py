#!/usr/bin/env python3
"""
Script to verify that showcase replacements are happening automatically.
"""

import os
import sys
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django
django.setup()

from django.utils import timezone
from datetime import timedelta
from tiktok.models import AffiliateLink, SampleProductMatch, NewSampleApplication

def verify_showcase_replacements():
    """Verify that showcase replacements are happening automatically"""
    
    print("🔍 Verifying Showcase Replacements")
    print("=" * 50)
    
    # 1. Check affiliate links with showcase usage
    print("1️⃣ Checking Affiliate Links...")
    
    total_links = AffiliateLink.objects.count()
    used_in_showcase = AffiliateLink.objects.filter(used_in_showcase=True).count()
    not_used_in_showcase = AffiliateLink.objects.filter(used_in_showcase=False).count()
    
    print(f"   📊 Total Affiliate Links: {total_links}")
    print(f"   ✅ Used in Showcase: {used_in_showcase}")
    print(f"   ⏳ Not Used in Showcase: {not_used_in_showcase}")
    
    if used_in_showcase > 0:
        print(f"   🎉 SUCCESS: {used_in_showcase} links have been used for showcase replacement!")
        
        # Show recent showcase replacements
        recent_replacements = AffiliateLink.objects.filter(
            used_in_showcase=True,
            showcase_updated_at__isnull=False
        ).order_by('-showcase_updated_at')[:5]
        
        print(f"\n   📋 Recent Showcase Replacements:")
        for i, link in enumerate(recent_replacements, 1):
            sample_rate = link.sample_commission_rate / 100 if link.sample_commission_rate else 0
            used_rate = link.used_commission_rate / 100 if link.used_commission_rate else 0
            improvement = used_rate - sample_rate
            
            print(f"      {i}. {link.creator} | {link.product_name[:40]}...")
            print(f"         Sample: {sample_rate:.2f}% → Used: {used_rate:.2f}% (+{improvement:.2f}%)")
            print(f"         Replaced: {link.showcase_updated_at.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"         Link: {link.affiliate_link[:50]}...")
            print()
    else:
        print(f"   ⚠️ No showcase replacements found yet")
    
    # 2. Check for potential replacements (better commission rates)
    print("2️⃣ Checking Potential Replacements...")
    
    # Find matches where campaign commission > sample commission
    better_commission_matches = SampleProductMatch.objects.filter(
        campaign_total_commission_rate__gt=models.F('sample_commission_rate')
    ).count()
    
    print(f"   🎯 Matches with Better Commission: {better_commission_matches}")
    
    if better_commission_matches > 0:
        print(f"   ✅ Found {better_commission_matches} opportunities for better commissions")
        
        # Show some examples
        examples = SampleProductMatch.objects.filter(
            campaign_total_commission_rate__gt=models.F('sample_commission_rate')
        )[:3]
        
        print(f"\n   📋 Examples of Better Commission Opportunities:")
        for i, match in enumerate(examples, 1):
            sample_rate = match.sample_commission_rate / 100 if match.sample_commission_rate else 0
            campaign_rate = match.campaign_total_commission_rate / 100 if match.campaign_total_commission_rate else 0
            improvement = campaign_rate - sample_rate
            
            print(f"      {i}. {match.creator} | {match.product_name[:40]}...")
            print(f"         Sample: {sample_rate:.2f}% | Campaign: {campaign_rate:.2f}% (+{improvement:.2f}%)")
            
            # Check if affiliate link was created for this match
            affiliate_link = AffiliateLink.objects.filter(
                sample_product_match=match
            ).first()
            
            if affiliate_link:
                status = "✅ Used in Showcase" if affiliate_link.used_in_showcase else "⏳ Link Created, Not Used Yet"
                print(f"         Status: {status}")
            else:
                print(f"         Status: ❌ No Affiliate Link Created Yet")
            print()
    else:
        print(f"   ⚠️ No better commission opportunities found")
    
    # 3. Check recent activity
    print("3️⃣ Checking Recent Activity...")
    
    # Check for recent sample applications
    recent_samples = NewSampleApplication.objects.filter(
        created_at__gte=timezone.now() - timedelta(days=7)
    ).count()
    
    # Check for recent matches
    recent_matches = SampleProductMatch.objects.filter(
        created_at__gte=timezone.now() - timedelta(days=7)
    ).count()
    
    # Check for recent affiliate links
    recent_links = AffiliateLink.objects.filter(
        generated_at__gte=timezone.now() - timedelta(days=7)
    ).count()
    
    print(f"   📊 Last 7 Days Activity:")
    print(f"      📋 New Sample Applications: {recent_samples}")
    print(f"      🎯 New Matches Created: {recent_matches}")
    print(f"      🔗 New Affiliate Links: {recent_links}")
    
    # 4. Overall status
    print("\n4️⃣ Overall Status:")
    
    if used_in_showcase > 0:
        print("   🎉 ✅ SHOWCASE REPLACEMENTS ARE WORKING!")
        print("   🎯 Automatic workflow is successfully replacing showcase products")
        print("   💰 Creators are getting better commission rates")
    elif total_links > 0 and not_used_in_showcase > 0:
        print("   ⏳ ✅ AFFILIATE LINKS ARE BEING CREATED")
        print("   🔄 Showcase replacements may be pending or in progress")
        print("   💡 Check if showcase replacement process is running")
    elif recent_matches > 0:
        print("   🎯 ✅ MATCHING IS WORKING")
        print("   🔄 Affiliate link generation may be pending")
        print("   💡 Check if affiliate link generation is running")
    elif recent_samples > 0:
        print("   📋 ✅ SAMPLE APPLICATIONS ARE BEING SYNCED")
        print("   🔄 Matching process may be pending")
        print("   💡 Check if matching process is running")
    else:
        print("   ⚠️ ❌ NO RECENT ACTIVITY DETECTED")
        print("   💡 Check if daily sync processes are running")
    
    # 5. Next steps
    print(f"\n📋 Next Steps to Verify:")
    print(f"1. Run matching manually: python manage.py match_sample_products --verbose")
    print(f"2. Check logs for showcase replacement messages")
    print(f"3. Monitor daily workflow at 00:20 AM GMT")
    print(f"4. Check TikTok Creator Center for actual showcase changes")
    print(f"5. Verify commission improvements in creator earnings")
    
    return {
        'total_links': total_links,
        'used_in_showcase': used_in_showcase,
        'better_commission_matches': better_commission_matches,
        'recent_activity': {
            'samples': recent_samples,
            'matches': recent_matches,
            'links': recent_links
        }
    }

if __name__ == "__main__":
    try:
        from django.db import models
        result = verify_showcase_replacements()
        
        # Exit with appropriate code
        if result['used_in_showcase'] > 0:
            print(f"\n🎉 SUCCESS: Showcase replacements are working!")
            sys.exit(0)
        else:
            print(f"\n⚠️ PENDING: No showcase replacements detected yet")
            sys.exit(1)
            
    except Exception as e:
        print(f"❌ Verification failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
