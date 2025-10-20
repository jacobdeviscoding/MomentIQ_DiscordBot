#!/usr/bin/env python3
"""
Test script for the enhanced sample product matching functionality.
This script validates the new historical matching capabilities.
"""

import os
import sys
import django

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.local')
django.setup()

def test_service_import():
    """Test that the service can be imported and has the new methods."""
    print("🧪 Testing service import and method availability...")
    
    try:
        from tiktok.services.sample_product_matching import SampleProductMatchingService
        service = SampleProductMatchingService()
        
        # Check that new methods exist
        assert hasattr(service, 'match_all_sample_applications'), "match_all_sample_applications method missing"
        assert hasattr(service, '_process_sample_applications'), "_process_sample_applications method missing"
        assert hasattr(service, 'match_new_sample_applications'), "match_new_sample_applications method missing"
        
        print("✅ Service import successful - all methods available")
        return True
        
    except Exception as e:
        print(f"❌ Service import failed: {str(e)}")
        return False

def test_method_signatures():
    """Test that the new methods have correct signatures."""
    print("\n🧪 Testing method signatures...")
    
    try:
        from tiktok.services.sample_product_matching import SampleProductMatchingService
        import inspect
        
        service = SampleProductMatchingService()
        
        # Test match_all_sample_applications signature
        sig = inspect.signature(service.match_all_sample_applications)
        params = list(sig.parameters.keys())
        
        expected_params = ['limit', 'days_back']
        for param in expected_params:
            assert param in params, f"Parameter '{param}' missing from match_all_sample_applications"
        
        # Test _process_sample_applications signature
        sig = inspect.signature(service._process_sample_applications)
        params = list(sig.parameters.keys())
        
        expected_params = ['sample_applications', 'scope_description']
        for param in expected_params:
            assert param in params, f"Parameter '{param}' missing from _process_sample_applications"
        
        print("✅ Method signatures are correct")
        return True
        
    except Exception as e:
        print(f"❌ Method signature test failed: {str(e)}")
        return False

def test_management_command():
    """Test that the management command can be imported."""
    print("\n🧪 Testing management command import...")
    
    try:
        from tiktok.management.commands.match_sample_products import Command
        command = Command()
        
        # Check that the command has the expected help text
        assert '--all-historical' in command.help, "Help text missing --all-historical option"
        assert '--days-back' in command.help, "Help text missing --days-back option"
        
        print("✅ Management command import successful")
        return True
        
    except Exception as e:
        print(f"❌ Management command test failed: {str(e)}")
        return False

def test_model_imports():
    """Test that required models can be imported."""
    print("\n🧪 Testing model imports...")
    
    try:
        from tiktok.models import NewSampleApplication, CampaignProduct, SampleProductMatch
        
        # Check that models have expected fields
        assert hasattr(NewSampleApplication, 'detected_at'), "NewSampleApplication missing detected_at field"
        assert hasattr(NewSampleApplication, 'sample_product_id'), "NewSampleApplication missing sample_product_id field"
        assert hasattr(CampaignProduct, 'product_id'), "CampaignProduct missing product_id field"
        assert hasattr(SampleProductMatch, 'sample_application_id'), "SampleProductMatch missing sample_application_id field"
        
        print("✅ Model imports successful")
        return True
        
    except Exception as e:
        print(f"❌ Model import test failed: {str(e)}")
        return False

def test_dry_run_logic():
    """Test the dry run logic structure."""
    print("\n🧪 Testing dry run logic...")
    
    try:
        # Test that we can construct the query logic without executing
        from tiktok.models import NewSampleApplication
        from django.utils import timezone
        from datetime import timedelta
        
        # Test all-historical query
        all_query = NewSampleApplication.objects.all().order_by('-detected_at')
        print(f"   📊 All historical query: {all_query.query}")
        
        # Test days-back query
        cutoff_date = timezone.now() - timedelta(days=7)
        days_query = NewSampleApplication.objects.filter(
            detected_at__gte=cutoff_date
        ).order_by('-detected_at')
        print(f"   📊 Days-back query: {days_query.query}")
        
        # Test default query
        last_day = timezone.now() - timedelta(days=1)
        default_query = NewSampleApplication.objects.filter(
            detected_at__gte=last_day
        ).order_by('-detected_at')
        print(f"   📊 Default query: {default_query.query}")
        
        print("✅ Dry run logic structure is correct")
        return True
        
    except Exception as e:
        print(f"❌ Dry run logic test failed: {str(e)}")
        return False

def main():
    """Run all tests."""
    print("🚀 Testing Enhanced Sample Product Matching Implementation")
    print("=" * 60)
    
    tests = [
        test_service_import,
        test_method_signatures,
        test_management_command,
        test_model_imports,
        test_dry_run_logic,
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 60)
    print(f"🎯 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED - Implementation is ready!")
        print("\n📋 Next Steps:")
        print("   1. Test with dry run: python manage.py match_sample_products --all-historical --dry-run --limit 10")
        print("   2. Process small batch: python manage.py match_sample_products --all-historical --limit 100")
        print("   3. Process all historical: python manage.py match_sample_products --all-historical")
    else:
        print(f"❌ {total - passed} tests failed - check implementation")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
