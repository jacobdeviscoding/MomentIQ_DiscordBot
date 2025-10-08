#!/usr/bin/env python3
"""
Clean Python cache files and test imports to resolve relative import issues.
"""

import os
import sys
import shutil
import subprocess
import django

def clean_python_cache():
    """Remove all Python cache files and directories."""
    print("🧹 Cleaning Python cache files...")
    
    # Find and remove __pycache__ directories
    for root, dirs, files in os.walk('.'):
        if '__pycache__' in dirs:
            cache_dir = os.path.join(root, '__pycache__')
            print(f"  Removing: {cache_dir}")
            shutil.rmtree(cache_dir)
            dirs.remove('__pycache__')
    
    # Find and remove .pyc files
    for root, dirs, files in os.walk('.'):
        for file in files:
            if file.endswith('.pyc') or file.endswith('.pyo'):
                pyc_file = os.path.join(root, file)
                print(f"  Removing: {pyc_file}")
                os.remove(pyc_file)
    
    print("✓ Python cache cleanup completed")

def test_campaign_imports():
    """Test the campaign handler imports specifically."""
    print("\n🧪 Testing campaign handler imports...")
    
    # Set up Django environment
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
    
    try:
        django.setup()
        print("✓ Django setup successful")
        
        # Test the specific imports that were failing
        print("Testing CampaignHandler import...")
        from tiktok.handlers.campaigns import CampaignHandler
        print("✓ CampaignHandler imported successfully")
        
        # Test instantiation
        print("Testing CampaignHandler instantiation...")
        handler = CampaignHandler()
        print("✓ CampaignHandler instantiated successfully")
        
        # Test the method that was failing
        print("Testing get_campaigns method exists...")
        if hasattr(handler, 'get_campaigns'):
            print("✓ get_campaigns method exists")
        else:
            print("❌ get_campaigns method not found")
            return False
        
        # Test all the imports within the campaigns handler
        print("Testing internal imports...")
        from tiktok.serializers.campaigns import CampaignSearchSerializer
        print("✓ CampaignSearchSerializer imported successfully")
        
        from tiktok.services.user import UserService
        print("✓ UserService imported successfully")
        
        from tiktok.services.partner import PartnerService
        print("✓ PartnerService imported successfully")
        
        from tiktok.commons import prepare_creator_auth_link
        print("✓ prepare_creator_auth_link imported successfully")
        
        from integration.tiktok import PartnerAPI, CampaignStatus
        print("✓ PartnerAPI and CampaignStatus imported successfully")
        
        print("\n🎉 All campaign handler imports successful!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        import traceback
        traceback.print_exc()
        return False
    except Exception as e:
        print(f"❌ Other error: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_file_contents():
    """Check the actual contents of the campaigns handler file."""
    print("\n📄 Checking campaigns handler file contents...")
    
    campaigns_file = "tiktok/handlers/campaigns.py"
    if os.path.exists(campaigns_file):
        with open(campaigns_file, 'r') as f:
            lines = f.readlines()
        
        print("First 15 lines of campaigns.py:")
        for i, line in enumerate(lines[:15], 1):
            print(f"{i:2d}: {line.rstrip()}")
        
        # Check for any relative imports
        relative_imports = []
        for i, line in enumerate(lines, 1):
            if line.strip().startswith('from ..'):
                relative_imports.append((i, line.strip()))
        
        if relative_imports:
            print("\n❌ Found relative imports:")
            for line_num, line in relative_imports:
                print(f"  Line {line_num}: {line}")
            return False
        else:
            print("\n✓ No relative imports found")
            return True
    else:
        print(f"❌ File not found: {campaigns_file}")
        return False

def main():
    """Main function to clean cache and test imports."""
    print("🚀 Starting import issue diagnosis and fix...")
    
    # Change to the correct directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Clean Python cache
    clean_python_cache()
    
    # Check file contents
    file_ok = check_file_contents()
    
    if file_ok:
        # Test imports
        import_ok = test_campaign_imports()
        
        if import_ok:
            print("\n✅ SUCCESS: All tests passed!")
            print("The relative import issue should be resolved.")
            print("Try restarting your Django server and testing the endpoint again.")
        else:
            print("\n❌ FAILED: Import tests failed.")
            print("There may still be an issue with the imports.")
    else:
        print("\n❌ FAILED: File content check failed.")
        print("There are still relative imports in the file.")
    
    print("\n📝 Next steps:")
    print("1. Restart your Django development server")
    print("2. Test the endpoint: POST /v1/tiktok/partner/campaigns/")
    print("3. If it still fails, check server logs for more details")

if __name__ == "__main__":
    main()
