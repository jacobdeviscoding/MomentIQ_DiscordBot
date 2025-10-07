#!/usr/bin/env python3
"""
Test the specific import that was failing in the campaigns endpoint.
"""

import os
import sys
import django

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')

try:
    django.setup()
    print("Django setup successful")
    
    # Test the specific import that was causing the issue
    print("Testing CampaignHandler import...")
    from tiktok.handlers.campaigns import CampaignHandler
    print("✓ SUCCESS: CampaignHandler imported successfully!")
    
    # Test instantiation
    print("Testing CampaignHandler instantiation...")
    handler = CampaignHandler()
    print("✓ SUCCESS: CampaignHandler instantiated successfully!")
    
    print("\n🎉 The relative import issue has been fixed!")
    
except ImportError as e:
    print(f"❌ IMPORT ERROR: {e}")
    print("The relative import issue still exists.")
except Exception as e:
    print(f"❌ OTHER ERROR: {e}")
    import traceback
    traceback.print_exc()
