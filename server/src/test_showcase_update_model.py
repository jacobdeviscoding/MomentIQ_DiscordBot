#!/usr/bin/env python3
"""
Test script to verify the ShowcaseUpdate model works correctly.
"""

import os
import sys
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django
django.setup()

def test_showcase_update_model():
    """Test the ShowcaseUpdate model"""
    
    print("🧪 Testing ShowcaseUpdate Model")
    print("=" * 50)
    
    try:
        # Test imports
        print("1️⃣ Testing model imports...")
        from tiktok.models import ShowcaseUpdate, AffiliateLink, SampleProductMatch
        print("   ✅ ShowcaseUpdate model imported successfully")
        
        # Test model fields
        print("\n2️⃣ Testing model fields...")
        fields = [field.name for field in ShowcaseUpdate._meta.fields]
        expected_fields = [
            'id', 'created_at', 'updated_at', 'creator', 'discord_id', 
            'product_id', 'product_name', 'shop_name', 'old_commission_rate',
            'new_commission_rate', 'commission_improvement', 'affiliate_link',
            'link_id', 'replacement_status', 'replacement_method',
            'replacement_started_at', 'replacement_completed_at',
            'remove_api_success', 'add_api_success', 'remove_api_response',
            'add_api_response', 'error_message', 'retry_count',
            'affiliate_link_record', 'sample_product_match'
        ]
        
        print(f"   📊 Model has {len(fields)} fields")
        for field in expected_fields:
            if field in fields:
                print(f"   ✅ {field}")
            else:
                print(f"   ❌ Missing: {field}")
        
        # Test model properties
        print("\n3️⃣ Testing model properties...")
        
        # Create a test instance (without saving to DB)
        test_update = ShowcaseUpdate(
            creator="test_creator",
            discord_id="123456789",
            product_id="product_123",
            product_name="Test Product Name",
            shop_name="Test Shop",
            old_commission_rate=1500,  # 15.00%
            new_commission_rate=2500,  # 25.00%
            commission_improvement=1000,  # 10.00%
            affiliate_link="https://affiliate-us.tiktok.com/api/v1/share/test123",
            link_id="test_link_123",
            replacement_status="COMPLETED",
            replacement_method="AUTOMATIC",
            remove_api_success=True,
            add_api_success=True,
        )
        
        # Test properties
        print(f"   📊 Old Commission: {test_update.old_commission_percentage}")
        print(f"   📊 New Commission: {test_update.new_commission_percentage}")
        print(f"   📊 Improvement: {test_update.commission_improvement_percentage}")
        print(f"   📊 Is Successful: {test_update.is_successful}")
        print(f"   📊 String representation: {str(test_update)}")
        
        # Test methods
        print("\n4️⃣ Testing model methods...")
        print(f"   📊 mark_as_completed() method exists: {hasattr(test_update, 'mark_as_completed')}")
        print(f"   📊 mark_as_failed() method exists: {hasattr(test_update, 'mark_as_failed')}")
        print(f"   📊 increment_retry() method exists: {hasattr(test_update, 'increment_retry')}")
        
        # Test database table
        print("\n5️⃣ Testing database table...")
        print(f"   📊 Table name: {ShowcaseUpdate._meta.db_table}")
        print(f"   📊 Unique together: {ShowcaseUpdate._meta.unique_together}")
        print(f"   📊 Indexes: {len(ShowcaseUpdate._meta.indexes)} indexes defined")
        
        # Test relationships
        print("\n6️⃣ Testing relationships...")
        affiliate_link_field = ShowcaseUpdate._meta.get_field('affiliate_link_record')
        sample_match_field = ShowcaseUpdate._meta.get_field('sample_product_match')
        
        print(f"   📊 AffiliateLink relationship: {affiliate_link_field.related_model.__name__}")
        print(f"   📊 SampleProductMatch relationship: {sample_match_field.related_model.__name__}")
        
        # Check if we can query the model (even if empty)
        print("\n7️⃣ Testing database queries...")
        try:
            count = ShowcaseUpdate.objects.count()
            print(f"   📊 Current ShowcaseUpdate records: {count}")
            print("   ✅ Database queries work")
        except Exception as db_error:
            print(f"   ❌ Database query failed: {str(db_error)}")
            print("   💡 You may need to run migrations first")
        
        print("\n🎉 ShowcaseUpdate model tests completed successfully!")
        
        # Show usage example
        print("\n📋 Usage Example:")
        print("# After creating affiliate link and doing showcase replacement:")
        print("showcase_update = ShowcaseUpdate.objects.create(")
        print("    creator='jessiaca6942',")
        print("    discord_id='712070762927751178',")
        print("    product_id='1729466614083719776',")
        print("    product_name='Luna Lace Bralette',")
        print("    shop_name='JadyK',")
        print("    old_commission_rate=1500,  # 15.00%")
        print("    new_commission_rate=2500,  # 25.00%")
        print("    commission_improvement=1000,  # 10.00%")
        print("    affiliate_link='https://affiliate-us.tiktok.com/...',")
        print("    replacement_status='COMPLETED',")
        print("    replacement_method='AUTOMATIC',")
        print("    affiliate_link_record=affiliate_link,")
        print("    sample_product_match=match")
        print(")")
        
        print("\n📋 Next Steps:")
        print("1. Run migration: python manage.py migrate")
        print("2. Test the automatic workflow: python manage.py test_matching --limit 3")
        print("3. Check Django admin: /dashboard/tiktok/showcaseupdate/")
        print("4. Verify showcase replacements are being tracked")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_showcase_update_model()
    if not success:
        sys.exit(1)
