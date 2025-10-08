#!/usr/bin/env python3
"""
Test script to verify the cipher fix for get_campaigns API.
This script will test the get_campaigns API without the incorrect category asset cipher.
"""

import os
import sys
import django
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings (matching existing debug scripts)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

try:
    django.setup()
    print("✅ Django setup successful")
    
    # Import after Django setup
    from core.logger import logger
    from integration.tiktok import PartnerAPI
    
    print("\n🧪 Testing get_campaigns API without incorrect cipher...")
    print("="*60)
    
    try:
        api = PartnerAPI()
        print("✅ PartnerAPI instantiated successfully")
        
        # Test with minimal parameters (should now work without cipher)
        print("\n🚀 Calling get_campaigns with default parameters...")
        print("📝 Note: This should now proceed without the incorrect category asset cipher")
        
        result = api.get_campaigns()
        
        print(f"🎉 SUCCESS: get_campaigns returned: {type(result)}")
        print(f"📊 Result length: {len(result) if result else 'None'}")
        
        if result:
            print(f"🔍 First few campaigns: {result[:2] if len(result) > 0 else 'Empty list'}")
            
            # Extract and display campaign IDs
            campaign_ids = [c.get('id', 'NO_ID') for c in result if isinstance(c, dict)]
            print(f"🆔 Campaign IDs found: {campaign_ids[:5]}")  # Show first 5 IDs
        else:
            print("📭 No campaigns returned (this might be expected if no campaigns exist)")
        
    except Exception as e:
        print(f"❌ ERROR in get_campaigns: {e}")
        print("🔍 Check the detailed logs above to see what went wrong")
        
        # Check if it's still the cipher error
        if "affiliate partner cipher" in str(e):
            print("⚠️ Still getting cipher error - may need different approach")
        elif "16032012" in str(e):
            print("⚠️ Still getting the same API error code - cipher issue persists")
        else:
            print("🔍 Different error - progress made!")
        
    print("\n" + "="*60)
    print("🏁 Test completed! Check the logs above for detailed information.")
    print("="*60)
        
except Exception as setup_error:
    print(f"❌ Django setup failed: {setup_error}")
    import traceback
    traceback.print_exc()
