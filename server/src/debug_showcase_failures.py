#!/usr/bin/env python3
"""
Debug script to examine failed showcase replacements.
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

def debug_showcase_failures():
    """Debug failed showcase replacements"""
    
    print("🔍 Debugging Failed Showcase Replacements")
    print("=" * 50)
    
    try:
        from tiktok.models import ShowcaseUpdate
        
        # Get failed showcase updates
        failed_updates = ShowcaseUpdate.objects.filter(
            replacement_status='FAILED'
        ).order_by('-replacement_started_at')
        
        print(f"📊 Found {failed_updates.count()} failed showcase updates")
        
        for i, update in enumerate(failed_updates[:5], 1):  # Show first 5
            print(f"\n🔍 Failed Update #{i} (ID: {update.id})")
            print(f"   Creator: {update.creator}")
            print(f"   Product: {update.product_name[:50]}...")
            print(f"   Product ID: {update.product_id}")
            print(f"   Commission: {update.old_commission_percentage} → {update.new_commission_percentage}")
            print(f"   Started: {update.replacement_started_at}")
            print(f"   Status: {update.replacement_status}")
            print(f"   Error: {update.error_message}")
            
            print(f"\n   🗑️ Remove API Call:")
            print(f"      Success: {update.remove_api_success}")
            print(f"      Response: {update.remove_api_response}")
            
            print(f"\n   ➕ Add API Call:")
            print(f"      Success: {update.add_api_success}")
            print(f"      Response: {update.add_api_response}")
            
            # Check the affiliate link
            if update.affiliate_link_record:
                affiliate_link = update.affiliate_link_record
                print(f"\n   🔗 Affiliate Link:")
                print(f"      Link: {affiliate_link.affiliate_link[:50]}...")
                print(f"      Used in Showcase: {affiliate_link.used_in_showcase}")
                print(f"      Showcase Updated: {affiliate_link.showcase_updated_at}")
            
            print("-" * 50)
        
        # Analyze common failure patterns
        print("\n📊 Failure Analysis:")
        
        # Count by error types
        remove_failures = failed_updates.filter(remove_api_success=False).count()
        add_failures = failed_updates.filter(add_api_success=False).count()
        both_failures = failed_updates.filter(remove_api_success=False, add_api_success=False).count()
        
        print(f"   Remove API failures: {remove_failures}")
        print(f"   Add API failures: {add_failures}")
        print(f"   Both API failures: {both_failures}")
        
        # Check for common error messages
        error_messages = failed_updates.exclude(error_message__isnull=True).values_list('error_message', flat=True)
        if error_messages:
            print(f"\n   Common error messages:")
            for error in set(error_messages):
                count = failed_updates.filter(error_message=error).count()
                print(f"      • {error} ({count} times)")
        
        # Check API response patterns
        print(f"\n📊 API Response Analysis:")
        
        # Sample remove responses
        remove_responses = failed_updates.exclude(
            remove_api_response__isnull=True
        ).values_list('remove_api_response', flat=True)[:3]
        
        if remove_responses:
            print(f"   Sample Remove API Responses:")
            for i, response in enumerate(remove_responses, 1):
                print(f"      {i}. {response}")
        
        # Sample add responses
        add_responses = failed_updates.exclude(
            add_api_response__isnull=True
        ).values_list('add_api_response', flat=True)[:3]
        
        if add_responses:
            print(f"   Sample Add API Responses:")
            for i, response in enumerate(add_responses, 1):
                print(f"      {i}. {response}")
        
        # Recommendations
        print(f"\n💡 Recommendations:")
        
        if both_failures == failed_updates.count():
            print("   • All failures involve both API calls failing")
            print("   • Check TikTok Creator API authentication")
            print("   • Verify creator access tokens are valid")
            print("   • Check if products actually exist in showcase")
        
        if remove_failures > 0:
            print("   • Remove API failures detected")
            print("   • Products might not be in showcase")
            print("   • Check if product IDs are correct")
        
        if add_failures > 0:
            print("   • Add API failures detected")
            print("   • Affiliate links might be invalid")
            print("   • Check affiliate link format")
        
        print(f"\n🔧 Next Steps:")
        print("1. Check the API response details above")
        print("2. Verify TikTok Creator API credentials")
        print("3. Test API calls manually with these product IDs")
        print("4. Check if products are actually in creator's showcase")
        print("5. Verify affiliate links are properly formatted")
        
        return True
        
    except Exception as e:
        print(f"❌ Debug failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = debug_showcase_failures()
    if not success:
        sys.exit(1)
