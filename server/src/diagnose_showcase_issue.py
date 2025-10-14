#!/usr/bin/env python3
"""
Simple diagnostic script to understand the showcase replacement issue.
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

def diagnose_issue():
    """Diagnose the showcase replacement issue"""
    
    print("🔍 Diagnosing Showcase Replacement Issue")
    print("=" * 50)
    
    try:
        from tiktok.models import ShowcaseUpdate, TTCreator
        
        # Check failed updates
        failed_updates = ShowcaseUpdate.objects.filter(replacement_status='FAILED')
        print(f"📊 Failed showcase updates: {failed_updates.count()}")
        
        if failed_updates.count() == 0:
            print("✅ No failed updates found")
            return True
        
        # Examine the first failed update
        update = failed_updates.first()
        print(f"\n📋 Examining Update #{update.id}:")
        print(f"   Creator: {update.creator}")
        print(f"   Discord ID: {update.discord_id}")
        print(f"   Product ID: {update.product_id}")
        print(f"   Started: {update.replacement_started_at}")
        
        # Check if creator exists in database
        print(f"\n👤 Creator Check:")
        try:
            creator = TTCreator.objects.get(discord_id=update.discord_id)
            print(f"   ✅ Creator found in database")
            print(f"   📊 Username: {creator.username}")
            print(f"   📊 Region: {creator.region}")
            print(f"   📊 Creator User ID: {creator.creator_user_id}")
        except TTCreator.DoesNotExist:
            print(f"   ❌ Creator NOT found in database")
            print(f"   💡 This could be why API calls are failing")
            return False
        
        # Check API responses
        print(f"\n🔍 API Response Analysis:")
        print(f"   Remove API Response: {update.remove_api_response}")
        print(f"   Add API Response: {update.add_api_response}")
        
        # Check if responses contain error information
        if update.remove_api_response:
            if isinstance(update.remove_api_response, dict):
                if 'error' in update.remove_api_response:
                    print(f"   ❌ Remove API Error: {update.remove_api_response['error']}")
                elif 'code' in update.remove_api_response:
                    code = update.remove_api_response['code']
                    if code is None:
                        print(f"   ⚠️ Remove API returned code=None (unexpected)")
                    else:
                        print(f"   📊 Remove API code: {code}")
        
        if update.add_api_response:
            if isinstance(update.add_api_response, dict):
                if 'error' in update.add_api_response:
                    print(f"   ❌ Add API Error: {update.add_api_response['error']}")
                elif 'code' in update.add_api_response:
                    code = update.add_api_response['code']
                    if code is None:
                        print(f"   ⚠️ Add API returned code=None (unexpected)")
                    else:
                        print(f"   📊 Add API code: {code}")
        
        # Check affiliate link
        print(f"\n🔗 Affiliate Link Check:")
        if update.affiliate_link_record:
            affiliate_link = update.affiliate_link_record
            print(f"   ✅ Affiliate link record exists")
            print(f"   📊 Link: {affiliate_link.affiliate_link[:50]}...")
            print(f"   📊 Used Commission Rate: {affiliate_link.used_commission_rate/100:.2f}%")
            print(f"   📊 Used in Showcase: {affiliate_link.used_in_showcase}")
        else:
            print(f"   ❌ No affiliate link record found")
        
        # Recommendations
        print(f"\n💡 Diagnosis & Recommendations:")
        
        if update.remove_api_response and update.add_api_response:
            if (isinstance(update.remove_api_response, dict) and 
                isinstance(update.add_api_response, dict)):
                
                remove_has_error = 'error' in update.remove_api_response
                add_has_error = 'error' in update.add_api_response
                
                if remove_has_error or add_has_error:
                    print("   🔧 API calls are throwing exceptions")
                    print("   📋 Possible causes:")
                    print("      • Creator authentication tokens expired")
                    print("      • Invalid Discord ID or Creator User ID")
                    print("      • Network connectivity issues")
                    print("      • TikTok API rate limiting")
                    
                    if remove_has_error:
                        print(f"      • Remove API error: {update.remove_api_response.get('error', 'Unknown')}")
                    if add_has_error:
                        print(f"      • Add API error: {update.add_api_response.get('error', 'Unknown')}")
                
                elif (update.remove_api_response.get('code') is None and 
                      update.add_api_response.get('code') is None):
                    print("   🔧 API calls returning unexpected response format")
                    print("   📋 Expected TikTok API response format:")
                    print("      {'code': 0, 'message': 'Success', 'data': {...}}")
                    print("   📋 But getting responses without 'code' field")
        
        print(f"\n🔧 Next Steps:")
        print("1. Check application logs for detailed error messages")
        print("2. Verify creator authentication tokens are valid")
        print("3. Test TikTok Creator API manually")
        print("4. Check if products are actually in creator's showcase")
        print("5. Verify affiliate links are properly formatted")
        
        # Show how to check logs
        print(f"\n📋 To check logs:")
        print("   Look for log messages containing:")
        print("   • '🗑️ Remove API call failed'")
        print("   • '❌ Add API call failed'")
        print("   • 'TikTokCreatorAPI'")
        print("   • Error messages from integration.tiktok")
        
        return True
        
    except Exception as e:
        print(f"❌ Diagnosis failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = diagnose_issue()
    if not success:
        sys.exit(1)
