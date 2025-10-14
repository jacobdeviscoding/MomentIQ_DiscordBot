#!/usr/bin/env python3
"""
Debug script to examine affiliate links and their format.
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

def debug_affiliate_links():
    """Debug affiliate links format and content"""
    
    print("🔍 Debugging Affiliate Links")
    print("=" * 50)
    
    try:
        from tiktok.models import AffiliateLink, ShowcaseUpdate
        
        # Get some affiliate links
        affiliate_links = AffiliateLink.objects.all()[:5]
        print(f"📊 Total affiliate links in database: {AffiliateLink.objects.count()}")
        
        if not affiliate_links:
            print("❌ No affiliate links found in database")
            return False
        
        print(f"\n🔗 Sample Affiliate Links:")
        for i, link in enumerate(affiliate_links, 1):
            print(f"\n{i}. Affiliate Link #{link.id}")
            print(f"   Creator: {link.creator}")
            print(f"   Product ID: {link.product_id}")
            print(f"   Product Name: {link.product_name[:50]}...")
            print(f"   Commission Rate: {link.used_commission_rate/100:.2f}%")
            print(f"   Link: {link.affiliate_link}")
            print(f"   Link Length: {len(link.affiliate_link)}")
            print(f"   Link ID: {link.link_id}")
            
            # Check if it's a full URL
            if link.affiliate_link.startswith('http'):
                print(f"   ✅ Full URL format")
                # Extract domain and path
                from urllib.parse import urlparse
                parsed = urlparse(link.affiliate_link)
                print(f"   📍 Domain: {parsed.netloc}")
                print(f"   📍 Path: {parsed.path}")
                print(f"   📍 Query: {parsed.query}")
            else:
                print(f"   ❌ Not a full URL - might be just a token")
        
        # Check showcase updates that failed
        print(f"\n🔍 Failed Showcase Updates:")
        failed_updates = ShowcaseUpdate.objects.filter(replacement_status='FAILED')
        
        for update in failed_updates[:3]:
            print(f"\n📋 ShowcaseUpdate #{update.id}")
            print(f"   Creator: {update.creator}")
            print(f"   Product: {update.product_name[:50]}...")
            
            if update.affiliate_link_record:
                affiliate_link = update.affiliate_link_record.affiliate_link
                print(f"   🔗 Affiliate Link: {affiliate_link}")
                print(f"   📏 Link Length: {len(affiliate_link)}")
                
                # Check if it matches expected format
                expected_patterns = [
                    'https://affiliate-us.tiktok.com/',
                    'https://tiktok.com/',
                    'https://affiliate.tiktok.com/',
                ]
                
                matches_pattern = any(affiliate_link.startswith(pattern) for pattern in expected_patterns)
                print(f"   ✅ Matches expected pattern: {matches_pattern}")
                
                if not matches_pattern:
                    print(f"   ⚠️ Unexpected link format!")
                    print(f"   💡 Expected to start with one of: {expected_patterns}")
            else:
                print(f"   ❌ No affiliate link record found")
            
            # Check API response for clues
            if update.add_api_response:
                print(f"   📄 Add API Response: {update.add_api_response}")
        
        # Test what the Discord bot expects
        print(f"\n🤖 Discord Bot Format Analysis:")
        print(f"   Discord bot constructs links as:")
        print(f"   https://affiliate-us.tiktok.com/api/v1/share/${{affiliateLink}}")
        print(f"   ")
        print(f"   This suggests 'affiliateLink' should be just the token/ID part")
        print(f"   But our CreatorAPI expects full URLs in the product_link array")
        
        # Recommendations
        print(f"\n💡 Recommendations:")
        print(f"1. Check if affiliate links are in correct format")
        print(f"2. Verify TikTok API documentation for add_product_to_showcase")
        print(f"3. Test with a known working affiliate link")
        print(f"4. Check if the issue is authentication vs link format")
        
        return True
        
    except Exception as e:
        print(f"❌ Debug failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = debug_affiliate_links()
    if not success:
        sys.exit(1)
