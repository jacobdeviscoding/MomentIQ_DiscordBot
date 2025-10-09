#!/usr/bin/env python3
"""
Test script to verify the sample product matching fix works correctly.
"""

import os
import sys
import django
from pathlib import Path

# Add the server/src directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

try:
    django.setup()
    print("✅ Django setup successful")
    
    from tiktok.models import NewSampleApplication, CampaignProduct, SampleProductMatch, TTCreator
    from tiktok.services.sample_product_matching import SampleProductMatchingService
    
    print("\n🧪 Testing field type handling...")
    
    # Check if we have sample applications
    sample_apps = NewSampleApplication.objects.all()[:3]
    
    if not sample_apps:
        print("⚠️ No sample applications found in database")
        print("   Run: python manage.py sync_sample_applications")
        sys.exit(0)
    
    print(f"📋 Found {len(sample_apps)} sample applications to test")
    
    # Test field extraction for each sample app
    for i, sample_app in enumerate(sample_apps, 1):
        print(f"\n🔍 Testing sample app {i}:")
        print(f"   Sample App ID: {sample_app.sample_application_id}")
        print(f"   Sample Product ID: {sample_app.sample_product_id}")
        
        # Test creator field extraction
        print(f"   Creator field type: {type(sample_app.creator)}")
        if sample_app.creator:
            print(f"   Creator object: {sample_app.creator}")
            if hasattr(sample_app.creator, 'username'):
                print(f"   Creator username: {sample_app.creator.username}")
            if hasattr(sample_app.creator, 'discord_id'):
                print(f"   Creator discord_id field: {sample_app.creator.discord_id}")
                if hasattr(sample_app.creator.discord_id, 'discord_id'):
                    print(f"   Creator discord_id value: {sample_app.creator.discord_id.discord_id}")
        
        # Test discord_id field
        print(f"   Discord ID field type: {type(sample_app.discord_id)}")
        print(f"   Discord ID value: {sample_app.discord_id}")
        
        # Test the extraction logic
        creator_value = ''
        discord_id_value = ''
        
        if sample_app.creator:
            if hasattr(sample_app.creator, 'username') and sample_app.creator.username:
                creator_value = sample_app.creator.username
            elif hasattr(sample_app.creator, '__str__'):
                creator_value = str(sample_app.creator)
            else:
                creator_value = str(sample_app.creator)
        
        if sample_app.discord_id:
            discord_id_value = str(sample_app.discord_id)
        elif sample_app.creator and hasattr(sample_app.creator, 'discord_id'):
            if hasattr(sample_app.creator.discord_id, 'discord_id'):
                discord_id_value = str(sample_app.creator.discord_id.discord_id)
            else:
                discord_id_value = str(sample_app.creator.discord_id)
        
        print(f"   ✅ Extracted creator: '{creator_value}' (type: {type(creator_value)})")
        print(f"   ✅ Extracted discord_id: '{discord_id_value}' (type: {type(discord_id_value)})")
        
        # Check if there are matching products
        matching_products = CampaignProduct.objects.filter(
            product_id=sample_app.sample_product_id
        )
        print(f"   🎯 Matching products found: {matching_products.count()}")
        
        if matching_products.exists():
            print(f"   📦 First matching product: {matching_products.first().name[:50]}...")
    
    # Test the service with a small limit
    print(f"\n🧪 Testing matching service with limit=1...")
    service = SampleProductMatchingService()
    
    try:
        result = service.match_new_sample_applications(limit=1)
        print("✅ Matching service completed successfully!")
        print(f"   Results: {result}")
        
        # Check if any matches were created
        if result['matches_created'] > 0 or result['matches_updated'] > 0:
            print("✅ Matches were created/updated successfully!")
            
            # Show a sample match
            latest_match = SampleProductMatch.objects.order_by('-created_at').first()
            if latest_match:
                print(f"   📋 Latest match:")
                print(f"      Creator: {latest_match.creator}")
                print(f"      Discord ID: {latest_match.discord_id}")
                print(f"      Product: {latest_match.product_name[:50]}...")
                print(f"      Sample Product ID: {latest_match.sample_product_id}")
                print(f"      Product ID: {latest_match.product_id}")
        else:
            print("ℹ️ No matches created (this is normal if no matching products exist)")
            
    except Exception as service_error:
        print(f"❌ Matching service failed: {service_error}")
        import traceback
        traceback.print_exc()
        
        # Check if it's still the same error
        if "Use a value compatible with CharField" in str(service_error):
            print("\n❌ The CharField error still exists!")
            print("   This means the fix didn't work completely.")
        else:
            print(f"\n⚠️ Different error occurred: {type(service_error).__name__}")
    
    print(f"\n📊 Current database status:")
    print(f"   Sample applications: {NewSampleApplication.objects.count()}")
    print(f"   Campaign products: {CampaignProduct.objects.count()}")
    print(f"   Sample product matches: {SampleProductMatch.objects.count()}")
    
    print(f"\n🎉 Field type handling test completed!")
    
except Exception as e:
    print(f"❌ Test failed: {e}")
    import traceback
    traceback.print_exc()
