#!/usr/bin/env python
"""
Test script to verify the simplified ShowcaseProduct model works correctly.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.models import ShowcaseProduct, TTCreator
from core.models import User


def test_showcase_model():
    """Test that the simplified ShowcaseProduct model works correctly."""
    print("🧪 Testing simplified ShowcaseProduct model...")
    
    try:
        # Get or create a test user and creator
        user, created = User.objects.get_or_create(
            discord_id='test_user_123',
            defaults={'first_name': 'Test', 'last_name': 'User'}
        )
        
        creator, created = TTCreator.objects.get_or_create(
            discord_id=user,
            defaults={'username': 'test_creator'}
        )
        
        print(f"✅ Test creator ready: {creator.username}")
        
        # Test creating a ShowcaseProduct with only essential fields
        showcase_product = ShowcaseProduct.objects.create(
            creator=creator,
            discord_id='test_user_123',
            product_id='test_product_456',
            commission_rate=3000,  # 30.00%
            collaboration_id='test_collab_789'
        )
        
        print(f"✅ ShowcaseProduct created successfully:")
        print(f"   ID: {showcase_product.id}")
        print(f"   Creator: {showcase_product.creator.username}")
        print(f"   Discord ID: {showcase_product.discord_id}")
        print(f"   Product ID: {showcase_product.product_id}")
        print(f"   Commission Rate: {showcase_product.commission_rate}")
        print(f"   Collaboration ID: {showcase_product.collaboration_id}")
        
        # Test the __str__ method
        str_repr = str(showcase_product)
        print(f"✅ String representation: {str_repr}")
        
        # Test the commission_rate_percentage property
        percentage = showcase_product.commission_rate_percentage
        print(f"✅ Commission percentage: {percentage:.2f}%")
        
        # Test querying
        found_product = ShowcaseProduct.objects.get(product_id='test_product_456')
        print(f"✅ Product found by query: {found_product.product_id}")
        
        # Clean up
        showcase_product.delete()
        print(f"✅ Test product cleaned up")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during test: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_admin_compatibility():
    """Test that the model works with Django Admin."""
    print("\n🧪 Testing Django Admin compatibility...")
    
    try:
        from django.contrib.admin.sites import site
        from tiktok.admin import ShowcaseProductAdmin
        from tiktok.models import ShowcaseProduct
        
        # Check if the admin is registered
        if ShowcaseProduct in site._registry:
            admin_class = site._registry[ShowcaseProduct]
            print(f"✅ ShowcaseProduct is registered in admin")
            print(f"   Admin class: {admin_class.__class__.__name__}")
            
            # Check list_display fields
            list_display = admin_class.list_display
            print(f"   List display fields: {list_display}")
            
            # Check search_fields
            search_fields = admin_class.search_fields
            print(f"   Search fields: {search_fields}")
            
            return True
        else:
            print(f"❌ ShowcaseProduct is not registered in admin")
            return False
            
    except Exception as e:
        print(f"❌ Error testing admin compatibility: {e}")
        return False


if __name__ == '__main__':
    print("🚀 Testing Simplified ShowcaseProduct Model")
    print("=" * 50)
    
    model_test = test_showcase_model()
    admin_test = test_admin_compatibility()
    
    if model_test and admin_test:
        print(f"\n🎉 All tests passed! The simplified ShowcaseProduct model is working correctly.")
        print(f"💡 You can now safely use the Django Admin interface.")
    else:
        print(f"\n💥 Some tests failed! Please check the errors above.")
        sys.exit(1)
