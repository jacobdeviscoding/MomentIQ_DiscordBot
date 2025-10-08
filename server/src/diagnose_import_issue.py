#!/usr/bin/env python3
"""
Comprehensive diagnostic script to identify the exact source of the relative import issue.
"""

import os
import sys
import re
import django

def find_relative_imports():
    """Find all files with relative imports in the tiktok package."""
    print("🔍 Scanning for relative imports in tiktok package...")
    
    relative_import_files = []
    tiktok_dir = "tiktok"
    
    if not os.path.exists(tiktok_dir):
        print(f"❌ Directory not found: {tiktok_dir}")
        return []
    
    for root, dirs, files in os.walk(tiktok_dir):
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        lines = content.split('\n')
                    
                    # Look for relative imports
                    for line_num, line in enumerate(lines, 1):
                        line = line.strip()
                        if line.startswith('from ..') or line.startswith('from .'):
                            relative_import_files.append({
                                'file': file_path,
                                'line': line_num,
                                'content': line
                            })
                except Exception as e:
                    print(f"⚠️  Error reading {file_path}: {e}")
    
    if relative_import_files:
        print(f"❌ Found {len(relative_import_files)} relative imports:")
        for item in relative_import_files:
            print(f"  {item['file']}:{item['line']} - {item['content']}")
    else:
        print("✅ No relative imports found!")
    
    return relative_import_files

def test_specific_imports():
    """Test the specific imports that are failing."""
    print("\n🧪 Testing specific imports...")
    
    # Set up Django environment
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
    
    try:
        django.setup()
        print("✅ Django setup successful")
    except Exception as e:
        print(f"❌ Django setup failed: {e}")
        return False
    
    # Test each import step by step
    imports_to_test = [
        ("core.responses", "ResponseMixin"),
        ("rest_framework.exceptions", "ValidationError"),
        ("core.responses", "Response"),
        ("rest_framework", "status"),
        ("core.logger", "logger"),
        ("integration.tiktok", "PartnerAPI"),
        ("integration.tiktok", "CampaignStatus"),
        ("tiktok.serializers.campaigns", "CampaignSearchSerializer"),
        ("tiktok.services.user", "UserService"),
        ("tiktok.services.partner", "PartnerService"),
        ("tiktok.commons", "prepare_creator_auth_link"),
    ]
    
    failed_imports = []
    
    for module, item in imports_to_test:
        try:
            print(f"  Testing: from {module} import {item}")
            exec(f"from {module} import {item}")
            print(f"    ✅ Success")
        except Exception as e:
            print(f"    ❌ Failed: {e}")
            failed_imports.append((module, item, str(e)))
    
    if failed_imports:
        print(f"\n❌ {len(failed_imports)} imports failed:")
        for module, item, error in failed_imports:
            print(f"  {module}.{item}: {error}")
        return False
    else:
        print("\n✅ All individual imports successful!")
    
    # Now test the full CampaignHandler import
    try:
        print("\n  Testing: from tiktok.handlers.campaigns import CampaignHandler")
        from tiktok.handlers.campaigns import CampaignHandler
        print("    ✅ CampaignHandler import successful")
        
        # Test instantiation
        print("  Testing: CampaignHandler()")
        handler = CampaignHandler()
        print("    ✅ CampaignHandler instantiation successful")
        
        return True
        
    except Exception as e:
        print(f"    ❌ CampaignHandler import/instantiation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_python_path():
    """Check Python path and module resolution."""
    print("\n🛤️  Checking Python path...")
    
    current_dir = os.getcwd()
    print(f"Current directory: {current_dir}")
    
    print("Python path:")
    for i, path in enumerate(sys.path):
        print(f"  {i}: {path}")
    
    # Check if current directory is in Python path
    if current_dir not in sys.path:
        print("⚠️  Current directory not in Python path, adding it...")
        sys.path.insert(0, current_dir)
    
    # Check if tiktok package can be found
    try:
        import tiktok
        print(f"✅ tiktok package found at: {tiktok.__file__}")
    except ImportError as e:
        print(f"❌ tiktok package not found: {e}")
        return False
    
    return True

def main():
    """Main diagnostic function."""
    print("🔬 Starting comprehensive import issue diagnosis...")
    print("=" * 60)
    
    # Change to the correct directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    print(f"Working directory: {os.getcwd()}")
    
    # Step 1: Check Python path
    path_ok = check_python_path()
    
    # Step 2: Find relative imports
    relative_imports = find_relative_imports()
    
    # Step 3: Test specific imports
    if path_ok:
        imports_ok = test_specific_imports()
    else:
        imports_ok = False
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 DIAGNOSIS SUMMARY:")
    print("=" * 60)
    
    if relative_imports:
        print("❌ ISSUE FOUND: Relative imports still exist")
        print("   ACTION: Fix the relative imports listed above")
    else:
        print("✅ No relative imports found")
    
    if not path_ok:
        print("❌ ISSUE FOUND: Python path problems")
        print("   ACTION: Check Django configuration and working directory")
    else:
        print("✅ Python path looks good")
    
    if not imports_ok:
        print("❌ ISSUE FOUND: Import failures")
        print("   ACTION: Check the failed imports listed above")
    else:
        print("✅ All imports working")
    
    if not relative_imports and path_ok and imports_ok:
        print("\n🎉 ALL CHECKS PASSED!")
        print("The relative import issue should be resolved.")
        print("If you're still getting the error, try:")
        print("1. Restart your Django server completely")
        print("2. Clear browser cache")
        print("3. Check server logs for more details")
    else:
        print("\n⚠️  ISSUES FOUND - see details above")

if __name__ == "__main__":
    main()
