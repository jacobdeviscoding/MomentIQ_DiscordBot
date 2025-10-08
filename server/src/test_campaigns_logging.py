#!/usr/bin/env python3
"""
Test script to verify enhanced logging in get_campaigns API.
This script will call the get_campaigns API and show all the detailed logs.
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
    from tiktok.handlers.campaigns import CampaignHandler
    from unittest.mock import Mock
    
    print("\n🧪 Testing enhanced logging in get_campaigns...")
    
    # Test 1: Test PartnerAPI directly
    print("\n" + "="*60)
    print("🔬 TEST 1: Testing PartnerAPI.get_campaigns() directly")
    print("="*60)
    
    try:
        api = PartnerAPI()
        print("✅ PartnerAPI instantiated successfully")
        
        # Test with minimal parameters
        print("\n🚀 Calling get_campaigns with default parameters...")
        result = api.get_campaigns()
        
        print(f"✅ SUCCESS: get_campaigns returned: {type(result)}")
        print(f"📊 Result length: {len(result) if result else 'None'}")
        
        if result:
            print(f"🔍 First few items: {result[:2] if len(result) > 0 else 'Empty list'}")
        
    except Exception as e:
        print(f"❌ ERROR in PartnerAPI.get_campaigns: {e}")
        print("🔍 This error should now have detailed logging above")
        
    # Test 2: Test CampaignHandler
    print("\n" + "="*60)
    print("🔬 TEST 2: Testing CampaignHandler.get_campaigns()")
    print("="*60)
    
    try:
        handler = CampaignHandler()
        print("✅ CampaignHandler instantiated successfully")
        
        # Create a mock request
        mock_request = Mock()
        mock_request.data = {
            "campaign_type": "MY_CAMPAIGNS",
            "query_type_filter": "DEFAULT"
        }
        
        print("\n🚀 Calling handler.get_campaigns with mock request...")
        response = handler.get_campaigns(mock_request)
        
        print(f"✅ SUCCESS: handler.get_campaigns returned: {type(response)}")
        if hasattr(response, 'data'):
            print(f"📊 Response data keys: {list(response.data.keys()) if response.data else 'None'}")
        
    except Exception as e:
        print(f"❌ ERROR in CampaignHandler.get_campaigns: {e}")
        print("🔍 This error should now have detailed logging above")
        
    print("\n" + "="*60)
    print("🎉 Test completed! Check the logs above for detailed error information.")
    print("="*60)
        
except Exception as setup_error:
    print(f"❌ Django setup failed: {setup_error}")
    import traceback
    traceback.print_exc()
