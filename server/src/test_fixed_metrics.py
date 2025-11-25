#!/usr/bin/env python
"""
Test the fixed creator metrics calculation
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from services.creator_metrics_service import CreatorMetricsService
from tiktok.models import TTCreator, ShowcaseUpdate
from django.db.models import Q

def test_fixed_metrics():
    """Test the fixed creator metrics calculation"""
    
    print("🧪 Testing Fixed Creator Metrics Calculation")
    print("=" * 60)
    
    # Initialize metrics service
    metrics_service = CreatorMetricsService()
    
    # First, let's test with a single creator who has showcase updates
    print("1️⃣ Finding a creator with showcase updates...")
    print("-" * 50)
    
    # Get a creator who has showcase updates
    showcase_updates = ShowcaseUpdate.objects.filter(
        replacement_status='COMPLETED'
    ).values('creator', 'discord_id').distinct()[:5]
    
    test_creator = None
    for update_info in showcase_updates:
        creator_username = update_info['creator']
        discord_id = update_info['discord_id']
        
        # Try to find matching TTCreator
        creator = None
        if discord_id:
            try:
                creator = TTCreator.objects.get(discord_id__id=discord_id)
                test_creator = creator
                break
            except TTCreator.DoesNotExist:
                pass
        
        if creator_username:
            try:
                creator = TTCreator.objects.get(username=creator_username)
                test_creator = creator
                break
            except TTCreator.DoesNotExist:
                pass
    
    if not test_creator:
        print("❌ No matching creator found for testing")
        return
    
    print(f"✅ Found test creator: {test_creator.username}")
    print(f"   Discord ID: {test_creator.discord_id.id if test_creator.discord_id else 'None'}")
    
    # Check showcase updates for this creator
    query = Q()
    if test_creator.discord_id and test_creator.discord_id.id:
        query |= Q(discord_id=str(test_creator.discord_id.id))
    if test_creator.username:
        query |= Q(creator=test_creator.username)
    query &= Q(replacement_status='COMPLETED', remove_api_success=True, add_api_success=True)
    
    creator_updates = ShowcaseUpdate.objects.filter(query)
    print(f"   Showcase updates found: {creator_updates.count()}")
    
    if creator_updates.count() > 0:
        print(f"   Sample updates:")
        for update in creator_updates[:3]:
            print(f"      • {update.product_name[:40]}... (${update.lowest_price_formatted})")
    
    # Test metrics calculation for this creator
    print(f"\n2️⃣ Testing metrics calculation for {test_creator.username}...")
    print("-" * 50)
    
    # Store original values
    original_products = test_creator.products_substituted
    original_gmv = test_creator.gmv_generated
    
    print(f"Before update:")
    print(f"   Products substituted: {original_products}")
    print(f"   GMV generated: ${original_gmv}")
    
    try:
        # Update metrics for this creator
        metrics_service.update_creator_metrics(test_creator)
        
        # Refresh from database
        test_creator.refresh_from_db()
        
        print(f"After update:")
        print(f"   Products substituted: {test_creator.products_substituted}")
        print(f"   GMV generated: ${test_creator.gmv_generated}")
        print(f"   Last updated: {test_creator.metrics_last_updated}")
        
        if test_creator.products_substituted > 0:
            avg_gmv = test_creator.gmv_generated / test_creator.products_substituted
            print(f"   Average GMV per product: ${avg_gmv:.2f}")
        
        print("✅ Single creator metrics update successful!")
        
    except Exception as e:
        print(f"❌ Error updating single creator metrics: {e}")
        import traceback
        traceback.print_exc()
    
    # Test full metrics update for a few creators
    print(f"\n3️⃣ Testing metrics update for first 5 creators...")
    print("-" * 50)
    
    try:
        # Reset stats
        metrics_service.stats = {
            'creators_updated': 0,
            'total_products_substituted': 0,
            'total_gmv_generated': 0,
            'errors': []
        }
        
        # Get first 5 creators
        creators = TTCreator.objects.all()[:5]
        
        for creator in creators:
            try:
                metrics_service.update_creator_metrics(creator)
                metrics_service.stats['creators_updated'] += 1
                print(f"   ✅ Updated: {creator.username}")
            except Exception as e:
                error_msg = f"Failed to update {creator.username}: {e}"
                metrics_service.stats['errors'].append(error_msg)
                print(f"   ❌ Error: {creator.username} - {e}")
        
        print(f"\n📊 Test Results:")
        print(f"   Creators updated: {metrics_service.stats['creators_updated']}")
        print(f"   Total products substituted: {metrics_service.stats['total_products_substituted']}")
        print(f"   Total GMV generated: ${metrics_service.stats['total_gmv_generated']}")
        print(f"   Errors: {len(metrics_service.stats['errors'])}")
        
        if metrics_service.stats['errors']:
            print(f"   Error details:")
            for error in metrics_service.stats['errors'][:3]:
                print(f"      • {error}")
        
    except Exception as e:
        print(f"❌ Error in batch update test: {e}")
    
    print(f"\n" + "=" * 60)
    print("✅ Fixed Metrics Test Completed!")
    
    print(f"\n📋 Next Steps:")
    print("1. If test successful, run full update:")
    print("   python manage.py update_creator_metrics --all-time --summary")
    print("2. Check results in Django admin")
    print("3. Run debug script if still seeing errors:")
    print("   python debug_showcase_data.py")

if __name__ == "__main__":
    test_fixed_metrics()
