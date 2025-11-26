#!/usr/bin/env python
"""
Test the Discord DM service fix
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from services.creator_dm_service import CreatorDMService

def test_dm_service():
    """Test the Discord DM service with the fix"""
    
    print("🧪 Testing Discord DM Service Fix")
    print("=" * 50)
    
    try:
        creator_dm_service = CreatorDMService()
        
        # Test with a small time window first
        print("📤 Testing showcase update DMs (last 24 hours)...")
        results = creator_dm_service.send_daily_showcase_updates_to_creators(hours_back=24)
        
        print(f"📊 Results:")
        print(f"   ✅ DMs sent: {results.get('dms_sent', 0)}")
        print(f"   ⏳ DMs queued: {results.get('dms_queued', 0)}")
        print(f"   ❌ DMs failed: {results.get('dms_failed', 0)}")
        print(f"   👥 Creators messaged: {results.get('creators_messaged', 0)}")
        print(f"   📋 Total updates: {results.get('total_updates', 0)}")
        
        # Show success rate
        total_attempts = results.get('dms_sent', 0) + results.get('dms_queued', 0) + results.get('dms_failed', 0)
        if total_attempts > 0:
            success_rate = (results.get('dms_sent', 0) + results.get('dms_queued', 0)) / total_attempts * 100
            print(f"   📈 Success rate: {success_rate:.1f}%")
        
        # Show any errors
        if results.get('dms_failed', 0) > 0:
            print(f"\n❌ Failed DMs:")
            if 'creator_details' in results:
                failed_creators = [c for c in results['creator_details'] if c.get('status') == 'failed']
                for creator in failed_creators[:5]:  # Show first 5 failures
                    print(f"   • {creator.get('creator', 'Unknown')}: {creator.get('error', 'Unknown error')}")
                
                if len(failed_creators) > 5:
                    print(f"   ... and {len(failed_creators) - 5} more failures")
        else:
            print(f"\n✅ No failed DMs!")
        
        # Test sample applications too
        print(f"\n📋 Testing sample application DMs...")
        sample_results = creator_dm_service.send_new_sample_applications_to_creators(hours_back=24)
        
        print(f"📊 Sample App Results:")
        print(f"   ✅ DMs sent: {sample_results.get('dms_sent', 0)}")
        print(f"   ⏳ DMs queued: {sample_results.get('dms_queued', 0)}")
        print(f"   ❌ DMs failed: {sample_results.get('dms_failed', 0)}")
        print(f"   👥 Creators messaged: {sample_results.get('creators_messaged', 0)}")
        
        print(f"\n" + "=" * 50)
        print(f"✅ Discord DM Service Test Complete!")
        
        # Summary
        total_sent = results.get('dms_sent', 0) + sample_results.get('dms_sent', 0)
        total_failed = results.get('dms_failed', 0) + sample_results.get('dms_failed', 0)
        
        if total_failed == 0:
            print(f"🎉 SUCCESS: All DMs sent successfully!")
        elif total_failed < total_sent:
            print(f"⚠️ PARTIAL SUCCESS: {total_sent} sent, {total_failed} failed")
        else:
            print(f"❌ ISSUES: {total_failed} failed DMs need investigation")
        
        return results, sample_results
        
    except Exception as e:
        print(f"❌ Error testing DM service: {e}")
        import traceback
        traceback.print_exc()
        return None, None

if __name__ == "__main__":
    test_dm_service()
