#!/usr/bin/env python3
"""
Test script to verify that the import fixes work correctly.
"""

import sys
import os

# Add the src directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all the fixed imports work correctly."""
    try:
        print("Testing campaigns handler imports...")
        from tiktok.handlers.campaigns import CampaignHandler
        print("✓ CampaignHandler imported successfully")
        
        print("Testing collaborations handler imports...")
        from tiktok.handlers.collaborations import TargetCollaborationHandler
        print("✓ TargetCollaborationHandler imported successfully")
        
        print("Testing creator handler imports...")
        from tiktok.handlers.creator import ShowCaseProductHandler
        print("✓ ShowCaseProductHandler imported successfully")
        
        print("Testing creator_info handler imports...")
        from tiktok.handlers.creator_info import CreatorInfoHandler
        print("✓ CreatorInfoHandler imported successfully")
        
        print("Testing sample_applications handler imports...")
        from tiktok.handlers.sample_applications import SampleApplicationHandler
        print("✓ SampleApplicationHandler imported successfully")
        
        print("Testing orders handler imports...")
        from tiktok.handlers.orders import OrderHandler
        print("✓ OrderHandler imported successfully")
        
        print("Testing category_assets handler imports...")
        from tiktok.handlers.category_assets import CategoryAssetHandler
        print("✓ CategoryAssetHandler imported successfully")
        
        print("\n🎉 All imports successful! The relative import issue has been fixed.")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)
