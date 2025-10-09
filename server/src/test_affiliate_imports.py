#!/usr/bin/env python3
"""
Test script to check what's causing the import issues with affiliate links.
"""

import os
import sys
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

print("Testing affiliate link imports step by step...")

try:
    print("1. Testing Django setup...")
    import django
    django.setup()
    print("✅ Django setup successful")
except Exception as e:
    print(f"❌ Django setup failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    print("2. Testing AffiliateLink model import...")
    from tiktok.models import AffiliateLink
    print("✅ AffiliateLink model imported successfully")
except Exception as e:
    print(f"❌ AffiliateLink model import failed: {e}")
    import traceback
    traceback.print_exc()

try:
    print("3. Testing affiliate links service import...")
    from tiktok.services.affiliate_links import AffiliateLinkService
    print("✅ AffiliateLinkService imported successfully")
except Exception as e:
    print(f"❌ AffiliateLinkService import failed: {e}")
    import traceback
    traceback.print_exc()

try:
    print("4. Testing campaigns view import...")
    from api.v1.tiktok.partner.campaigns import GenerateAffiliateLinkView
    print("✅ GenerateAffiliateLinkView imported successfully")
except Exception as e:
    print(f"❌ GenerateAffiliateLinkView import failed: {e}")
    import traceback
    traceback.print_exc()

try:
    print("5. Testing URL patterns import...")
    from api.v1.tiktok.partner.urls import urlpatterns
    print("✅ URL patterns imported successfully")
    print(f"   Found {len(urlpatterns)} URL patterns")
except Exception as e:
    print(f"❌ URL patterns import failed: {e}")
    import traceback
    traceback.print_exc()

print("\n🎉 Import test completed!")
