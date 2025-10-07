#!/usr/bin/env python3
"""
Simple test to check if the campaigns handler can be imported.
"""

try:
    print("Testing campaigns handler import...")
    from tiktok.handlers.campaigns import CampaignHandler
    print("SUCCESS: CampaignHandler imported successfully!")
    
    # Try to instantiate it
    handler = CampaignHandler()
    print("SUCCESS: CampaignHandler instantiated successfully!")
    
except ImportError as e:
    print(f"IMPORT ERROR: {e}")
except Exception as e:
    print(f"OTHER ERROR: {e}")
