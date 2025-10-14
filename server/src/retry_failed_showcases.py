#!/usr/bin/env python3
"""
Script to retry failed showcase replacements with corrected success detection logic.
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

def retry_failed_showcases():
    """Retry failed showcase replacements with corrected logic"""
    
    print("🔄 Retrying Failed Showcase Replacements")
    print("=" * 50)
    
    try:
        from tiktok.models import ShowcaseUpdate
        from django.utils import timezone
        
        # Get failed showcase updates
        failed_updates = ShowcaseUpdate.objects.filter(
            replacement_status='FAILED'
        ).order_by('-replacement_started_at')
        
        print(f"📊 Found {failed_updates.count()} failed showcase updates")
        
        if failed_updates.count() == 0:
            print("✅ No failed updates to retry")
            return True
        
        # Analyze the API responses to see if they were actually successful
        print("\n🔍 Analyzing API responses...")
        
        corrected_count = 0
        still_failed_count = 0
        
        for update in failed_updates:
            print(f"\n📋 Update #{update.id} - {update.creator}")
            print(f"   Product: {update.product_name[:50]}...")
            
            # Check remove API response
            remove_response = update.remove_api_response
            if isinstance(remove_response, dict):
                remove_code = remove_response.get('code')
                remove_actually_successful = remove_code == 0
                print(f"   🗑️ Remove API - Code: {remove_code}, Actually successful: {remove_actually_successful}")
            else:
                remove_actually_successful = False
                print(f"   🗑️ Remove API - Non-dict response: {remove_response}")
            
            # Check add API response
            add_response = update.add_api_response
            if isinstance(add_response, dict):
                add_code = add_response.get('code')
                add_actually_successful = add_code == 0
                print(f"   ➕ Add API - Code: {add_code}, Actually successful: {add_actually_successful}")
            else:
                add_actually_successful = False
                print(f"   ➕ Add API - Non-dict response: {add_response}")
            
            # Update the record if both operations were actually successful
            if remove_actually_successful and add_actually_successful:
                print(f"   ✅ Both operations were actually successful! Correcting status...")
                
                # Update the success flags
                update.remove_api_success = True
                update.add_api_success = True
                update.replacement_status = 'COMPLETED'
                update.replacement_completed_at = timezone.now()
                update.error_message = None
                update.save()
                
                # Update the affiliate link record
                if update.affiliate_link_record:
                    affiliate_link = update.affiliate_link_record
                    affiliate_link.used_in_showcase = True
                    affiliate_link.showcase_updated_at = timezone.now()
                    affiliate_link.save()
                    print(f"   📝 AffiliateLink updated: used_in_showcase=True")
                
                corrected_count += 1
                print(f"   🎉 Status corrected to COMPLETED!")
                
            else:
                print(f"   ❌ Still failed - Remove: {remove_actually_successful}, Add: {add_actually_successful}")
                still_failed_count += 1
                
                # Show the actual error messages
                if isinstance(remove_response, dict) and remove_response.get('code') != 0:
                    print(f"      Remove error: {remove_response.get('message', 'No message')}")
                if isinstance(add_response, dict) and add_response.get('code') != 0:
                    print(f"      Add error: {add_response.get('message', 'No message')}")
        
        print(f"\n📊 Retry Results:")
        print(f"   ✅ Corrected to successful: {corrected_count}")
        print(f"   ❌ Still failed: {still_failed_count}")
        
        if corrected_count > 0:
            print(f"\n🎉 SUCCESS! {corrected_count} showcase replacements were actually successful!")
            print("   The issue was incorrect success detection logic (looking for 'success' field instead of 'code' field)")
            print("   These replacements have been marked as COMPLETED and affiliate links updated")
        
        if still_failed_count > 0:
            print(f"\n⚠️ {still_failed_count} replacements are genuinely failed")
            print("   Check the error messages above for details")
            print("   Common issues:")
            print("   • Product not in showcase (can't remove)")
            print("   • Invalid affiliate link format")
            print("   • Creator authentication issues")
            print("   • Product no longer available")
        
        print(f"\n🔧 Future showcase replacements will use the corrected logic")
        print("   (TikTok API responses use 'code: 0' for success, not 'success: true')")
        
        return True
        
    except Exception as e:
        print(f"❌ Retry failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = retry_failed_showcases()
    if not success:
        sys.exit(1)
