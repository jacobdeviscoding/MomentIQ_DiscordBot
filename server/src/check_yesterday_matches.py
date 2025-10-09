#!/usr/bin/env python3
"""
Script to check if sample product matching worked yesterday.
"""

import os
import sys
import django
from pathlib import Path
from datetime import datetime, timedelta

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

try:
    django.setup()
    print("✅ Django setup successful")
    
    from django.utils import timezone
    from tiktok.models import SampleProductMatch, NewSampleApplication, CampaignProduct, AffiliateLink
    
    # Calculate yesterday's date range
    now = timezone.now()
    yesterday_start = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday_end = (now - timedelta(days=1)).replace(hour=23, minute=59, second=59, microsecond=999999)
    
    print(f"\n📅 Checking activity for yesterday: {yesterday_start.strftime('%Y-%m-%d')}")
    print(f"   Time range: {yesterday_start} to {yesterday_end}")
    
    # 1. Check Sample Product Matches created yesterday
    print(f"\n🔍 SAMPLE PRODUCT MATCHES - Yesterday")
    print("=" * 50)
    
    yesterday_matches = SampleProductMatch.objects.filter(
        match_date__range=[yesterday_start, yesterday_end]
    )
    
    match_count = yesterday_matches.count()
    print(f"📊 Total matches created yesterday: {match_count}")
    
    if match_count > 0:
        print("✅ Sample product matching system worked yesterday!")
        
        # Show breakdown by creator
        from django.db.models import Count
        creator_breakdown = yesterday_matches.values('creator').annotate(
            count=Count('id')
        ).order_by('-count')
        
        print(f"\n👥 Matches by creator:")
        for item in creator_breakdown[:10]:  # Top 10 creators
            print(f"   - {item['creator']}: {item['count']} matches")
        
        # Show breakdown by shop
        shop_breakdown = yesterday_matches.values('shop_name').annotate(
            count=Count('id')
        ).order_by('-count')
        
        print(f"\n🏪 Matches by shop:")
        for item in shop_breakdown[:5]:  # Top 5 shops
            print(f"   - {item['shop_name']}: {item['count']} matches")
        
        # Show sample matches
        print(f"\n📋 Sample matches from yesterday:")
        sample_matches = yesterday_matches[:5]
        for match in sample_matches:
            print(f"   - {match.creator}: {match.product_name[:40]}... ({match.match_date.strftime('%H:%M')})")
        
        # Check match status
        status_breakdown = yesterday_matches.values('match_status').annotate(
            count=Count('id')
        )
        print(f"\n📈 Match status breakdown:")
        for item in status_breakdown:
            print(f"   - {item['match_status']}: {item['count']} matches")
            
    else:
        print("❌ No sample product matches created yesterday")
        print("   This could mean:")
        print("   1. No new sample applications were processed")
        print("   2. No matching campaign products were found")
        print("   3. The matching system didn't run")
        print("   4. There was an error in the matching process")
    
    # 2. Check New Sample Applications from yesterday
    print(f"\n📱 NEW SAMPLE APPLICATIONS - Yesterday")
    print("=" * 50)
    
    yesterday_sample_apps = NewSampleApplication.objects.filter(
        created_at__range=[yesterday_start, yesterday_end]
    )
    
    sample_app_count = yesterday_sample_apps.count()
    print(f"📊 New sample applications yesterday: {sample_app_count}")
    
    if sample_app_count > 0:
        print("✅ New sample applications were created yesterday")
        
        # Show sample applications
        print(f"\n📋 Sample applications from yesterday:")
        for app in yesterday_sample_apps[:5]:
            print(f"   - {app.creator}: {app.product_title[:40]}... ({app.created_at.strftime('%H:%M')})")
    else:
        print("⚠️ No new sample applications created yesterday")
        print("   This could mean no new sample requests were detected")
    
    # 3. Check Campaign Products updated yesterday
    print(f"\n📦 CAMPAIGN PRODUCTS - Yesterday")
    print("=" * 50)
    
    yesterday_products = CampaignProduct.objects.filter(
        last_synced_at__range=[yesterday_start, yesterday_end]
    )
    
    product_count = yesterday_products.count()
    print(f"📊 Campaign products synced yesterday: {product_count}")
    
    if product_count > 0:
        print("✅ Campaign products were synced yesterday")
    else:
        print("⚠️ No campaign products synced yesterday")
        print("   This could mean the campaign products sync didn't run")
    
    # 4. Check Affiliate Links generated yesterday
    print(f"\n🔗 AFFILIATE LINKS - Yesterday")
    print("=" * 50)
    
    yesterday_links = AffiliateLink.objects.filter(
        generated_at__range=[yesterday_start, yesterday_end]
    )
    
    link_count = yesterday_links.count()
    print(f"📊 Affiliate links generated yesterday: {link_count}")
    
    if link_count > 0:
        print("✅ Affiliate links were generated yesterday")
        
        # Show commission improvements
        print(f"\n💰 Commission improvements:")
        for link in yesterday_links[:5]:
            improvement = link.commission_improvement
            print(f"   - {link.creator}: {improvement} better commission")
    else:
        print("ℹ️ No affiliate links generated yesterday")
        print("   This is normal if no matches had better campaign commissions")
    
    # 5. Overall System Health Check
    print(f"\n🏥 SYSTEM HEALTH CHECK")
    print("=" * 50)
    
    # Check if matching process ran (look for any activity yesterday)
    any_activity = (match_count > 0 or sample_app_count > 0 or product_count > 0)
    
    if any_activity:
        print("✅ System showed activity yesterday - matching process likely ran")
    else:
        print("❌ No activity detected yesterday - system may not have run")
    
    # Check for errors (look at recent matches with no product matches)
    if sample_app_count > 0 and match_count == 0:
        print("⚠️ WARNING: Sample applications exist but no matches created")
        print("   This suggests:")
        print("   1. Campaign products may not be synced")
        print("   2. Product IDs don't match between sample apps and campaign products")
        print("   3. Matching process encountered errors")
    
    # Success rate calculation
    if sample_app_count > 0:
        success_rate = (match_count / sample_app_count) * 100
        print(f"📈 Match success rate: {success_rate:.1f}% ({match_count}/{sample_app_count})")
        
        if success_rate > 50:
            print("✅ Good success rate - system working well")
        elif success_rate > 0:
            print("⚠️ Low success rate - may need investigation")
        else:
            print("❌ Zero success rate - system needs attention")
    
    # 6. Recommendations
    print(f"\n📋 RECOMMENDATIONS")
    print("=" * 50)
    
    if match_count > 0:
        print("✅ System worked yesterday. Consider:")
        print("   - Check Django admin for match details")
        print("   - Review any affiliate links generated")
        print("   - Send notifications to creators about matches")
    else:
        print("🔧 System needs attention. Next steps:")
        print("   1. Check logs for errors: grep 'ERROR' /var/log/your-app.log")
        print("   2. Verify sample applications sync: python manage.py sync_sample_applications --dry-run")
        print("   3. Verify campaign products sync: python manage.py sync_campaign_products --dry-run")
        print("   4. Test matching manually: python manage.py match_sample_products --dry-run --verbose")
    
    print(f"\n🎉 Yesterday's activity check completed!")
    
except Exception as e:
    print(f"❌ Check failed: {e}")
    import traceback
    traceback.print_exc()
