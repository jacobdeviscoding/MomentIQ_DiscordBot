#!/usr/bin/env python3
"""
Script to run the migration and test the PartnerInfo fix.
"""

import os
import sys
import django
import subprocess

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')

def run_migration():
    """Run the Django migration."""
    try:
        print("Running Django migration...")
        result = subprocess.run([
            sys.executable, 'manage.py', 'migrate'
        ], capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__)))
        
        if result.returncode == 0:
            print("✓ Migration completed successfully!")
            print(result.stdout)
        else:
            print("❌ Migration failed!")
            print("STDOUT:", result.stdout)
            print("STDERR:", result.stderr)
            return False
        return True
    except Exception as e:
        print(f"❌ Error running migration: {e}")
        return False

def test_partner_info():
    """Test the PartnerInfo model with null discord_id."""
    try:
        django.setup()
        print("\nTesting PartnerInfo model...")
        
        from tiktok.models import PartnerInfo, CategoryAsset
        from tiktok.services.partner import PartnerService
        
        # Clean up any existing test data
        PartnerInfo.objects.filter(discord_id=None).delete()
        print("Cleaned up existing test data")
        
        # Test the PartnerService.save_category_assets method
        print("Testing PartnerService.save_category_assets...")
        partner_service = PartnerService()
        
        # Mock category assets data
        mock_category_assets = [
            {
                "cipher": "test_cipher_1",
                "target_market": "US",
                "category": {
                    "id": "cat_123",
                    "name": "Test Category 1"
                }
            }
        ]
        
        saved_assets = partner_service.save_category_assets(None, mock_category_assets)
        print(f"✓ SUCCESS: Saved {len(saved_assets)} category assets")
        
        # Test retrieving category assets
        retrieved_assets = partner_service.get_category_assets(None)
        print(f"✓ SUCCESS: Retrieved {len(retrieved_assets)} category assets")
        
        # Clean up test data
        PartnerInfo.objects.filter(discord_id=None).delete()
        print("✓ Test data cleaned up")
        
        return True
        
    except Exception as e:
        print(f"❌ ERROR testing PartnerInfo: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🚀 Running migration and testing PartnerInfo fix...")
    
    # Run migration first
    migration_success = run_migration()
    
    if migration_success:
        # Test the fix
        test_success = test_partner_info()
        
        if test_success:
            print("\n🎉 SUCCESS: Migration and PartnerInfo fix completed!")
            print("The category assets sync endpoint should now work properly.")
        else:
            print("\n❌ FAILED: PartnerInfo test failed.")
    else:
        print("\n❌ FAILED: Migration failed.")
    
    print("\nYou can now test the endpoint:")
    print("POST /v1/tiktok/partner/category-assets/sync/")
