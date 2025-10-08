#!/usr/bin/env python3
"""
Test script to verify the Creator matchmaking cipher is being used correctly.
"""

import os
import sys
import django
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

try:
    django.setup()
    print("✅ Django setup successful")
    
    # Test cipher selection
    print("\n🔍 Testing cipher selection...")
    from tiktok.services.partner import PartnerService
    
    partner_service = PartnerService()
    
    try:
        # Get all category assets
        category_assets = partner_service.get_category_assets(None)
        print(f"📊 Found {len(category_assets)} category assets")
        
        # Look for the Creator matchmaking cipher
        creator_matchmaking_cipher = None

        print("\n🔍 Available ciphers:")
        for i, asset in enumerate(category_assets):
            cipher = getattr(asset, 'cipher', 'NO_CIPHER')
            category_name = getattr(asset, 'category_name', 'NO_NAME')
            category_id = getattr(asset, 'category_id', 'NO_ID')
            print(f"  {i+1}. {cipher[:30]}... - {category_name} (ID: {category_id})")

            # Look for Creator matchmaking by name or category_id 839312
            if 'Creator matchmaking' in category_name or str(category_id) == '839312':
                creator_matchmaking_cipher = cipher
                print(f"    ✅ FOUND CREATOR MATCHMAKING CIPHER: {category_name}")

        if creator_matchmaking_cipher:
            print(f"\n✅ Creator matchmaking cipher found: {creator_matchmaking_cipher[:30]}...")
        else:
            print(f"\n❌ Creator matchmaking cipher not found")
            print(f"🎯 Looking for: category_name containing 'Creator matchmaking' or category_id '839312'")
            
        # Test the campaigns API with the new cipher logic
        print("\n🧪 Testing campaigns API with updated cipher logic...")
        from integration.tiktok import PartnerAPI
        
        try:
            api = PartnerAPI()
            print("✅ PartnerAPI instantiated successfully")
            
            # This should now use the Creator matchmaking cipher
            print("\n🚀 Calling get_campaigns (should use Creator matchmaking cipher)...")
            result = api.get_campaigns()
            
            print(f"🎉 SUCCESS: get_campaigns returned: {type(result)}")
            print(f"📊 Result length: {len(result) if result else 'None'}")
            
            if result:
                campaign_ids = [c.get('id', 'NO_ID') for c in result[:3]]
                print(f"🔍 Sample campaign IDs: {campaign_ids}")
            
        except Exception as api_error:
            print(f"❌ API call failed: {api_error}")
            
            # Check if it's still the cipher error
            if "affiliate partner cipher" in str(api_error):
                print("⚠️ Still getting cipher error - may need different parameter name")
            elif "16032012" in str(api_error):
                print("⚠️ Still getting the same API error code")
            else:
                print("🔍 Different error - progress made!")
                
    except Exception as cipher_error:
        print(f"❌ Cipher selection failed: {cipher_error}")
        import traceback
        traceback.print_exc()
        
except Exception as setup_error:
    print(f"❌ Django setup failed: {setup_error}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("🎯 Summary:")
print("- Updated code to specifically use Creator matchmaking cipher")
print("- Searches by category name 'Creator matchmaking' or category_id '839312'")
print("- Added both 'category_asset_cipher' and 'affiliate_partner_cipher' parameters")
print("- This should resolve the 'only affiliate partner cipher can access this api' error")
print("="*60)
