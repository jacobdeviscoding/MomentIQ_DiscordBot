#!/usr/bin/env python
"""
Simple script to test if the ShowcaseProduct model imports correctly.
"""

import os
import sys

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')

try:
    import django
    django.setup()
    print("✅ Django setup successful")
    
    # Test core imports
    from core.mixins import CreatedAndUpdatedAtMixin
    print("✅ CreatedAndUpdatedAtMixin imported successfully")
    
    # Test TikTok model imports
    from tiktok.models import TTCreator, SampleApplication, NewSampleApplication
    print("✅ Existing TikTok models imported successfully")
    
    # Test the new ShowcaseProduct model
    from tiktok.models import ShowcaseProduct
    print("✅ ShowcaseProduct model imported successfully")
    
    # Test the service imports
    from tiktok.services.showcase_products import ShowcaseProductService
    print("✅ ShowcaseProductService imported successfully")
    
    from tiktok.services.sample_applications import SampleApplicationService
    print("✅ SampleApplicationService imported successfully")
    
    print("\n🎉 All imports successful! The fix worked.")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ Unexpected error: {e}")
    sys.exit(1)
