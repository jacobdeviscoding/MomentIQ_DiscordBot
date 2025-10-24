#!/usr/bin/env python3
"""
Cleanup script to remove migrated SampleApplication records from NewSampleApplication table.
This removes the test data added by migrate_sample_to_new_sample.py script.
"""

import os
import sys
import django
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from django.db import transaction
from tiktok.tables.sample_applications import SampleApplication, NewSampleApplication
from core.logger import logger


def cleanup_migrated_samples():
    """
    Remove all NewSampleApplication records that were migrated from SampleApplication.
    Keeps only the original "new" sample applications detected by the daily sync.
    """
    print("🧹 Starting cleanup: Remove migrated samples from NewSampleApplication")
    print("=" * 70)
    
    # Get counts before cleanup
    total_new_samples = NewSampleApplication.objects.count()
    total_original_samples = SampleApplication.objects.count()
    
    print(f"📦 Current NewSampleApplication records: {total_new_samples}")
    print(f"📦 Current SampleApplication records: {total_original_samples}")
    
    if total_new_samples == 0:
        print("⚠️ No NewSampleApplication records to clean up")
        return
    
    # Find migrated records by matching sample_application_id with SampleApplication table
    print(f"\n🔍 Finding migrated records...")
    
    # Get all sample_application_ids from SampleApplication table
    original_sample_ids = set(
        SampleApplication.objects.values_list('sample_application_id', flat=True)
    )
    
    print(f"📊 Found {len(original_sample_ids)} unique sample application IDs in original table")
    
    # Find NewSampleApplication records that match original sample_application_ids
    migrated_records = NewSampleApplication.objects.filter(
        sample_application_id__in=original_sample_ids
    )
    
    migrated_count = migrated_records.count()
    
    print(f"📊 Found {migrated_count} migrated records in NewSampleApplication table")
    
    if migrated_count == 0:
        print("✅ No migrated records found - nothing to clean up")
        return
    
    # Show some examples before deletion
    print(f"\n📋 Examples of records to be deleted:")
    for i, record in enumerate(migrated_records[:5], 1):
        print(f"   {i}. ID: {record.id}")
        print(f"      Sample App ID: {record.sample_application_id}")
        print(f"      Creator: {record.creator.username if record.creator else 'N/A'}")
        print(f"      Product ID: {record.sample_product_id}")
        print(f"      Commission: {record.commission_rate/100:.2f}%" if record.commission_rate else "      Commission: N/A")
        print()
    
    if migrated_count > 5:
        print(f"   ... and {migrated_count - 5} more records")
    
    # Confirm deletion
    print(f"\n⚠️ WARNING: This will delete {migrated_count} records from NewSampleApplication table")
    print(f"💡 This will keep only the original 'new' sample applications detected by daily sync")
    
    # For safety, let's add a confirmation
    confirmation = input(f"\nType 'DELETE' to confirm deletion of {migrated_count} records: ")
    
    if confirmation != 'DELETE':
        print("❌ Cleanup cancelled - no records were deleted")
        return
    
    # Perform deletion
    print(f"\n🗑️ Deleting {migrated_count} migrated records...")
    
    try:
        with transaction.atomic():
            deleted_count, deleted_details = migrated_records.delete()
            
            print(f"✅ Successfully deleted {deleted_count} records")
            print(f"📊 Deletion details: {deleted_details}")
            
    except Exception as e:
        print(f"❌ Error during deletion: {e}")
        return
    
    # Verify final counts
    final_new_samples = NewSampleApplication.objects.count()
    remaining_records = total_new_samples - deleted_count
    
    print(f"\n📊 Cleanup Results:")
    print(f"   🗑️ Records deleted: {deleted_count}")
    print(f"   📦 Records remaining: {final_new_samples}")
    print(f"   ✅ Expected remaining: {remaining_records}")
    
    if final_new_samples == remaining_records:
        print(f"✅ Cleanup completed successfully!")
        print(f"💡 NewSampleApplication now contains only original 'new' sample applications")
    else:
        print(f"⚠️ Warning: Count mismatch - please verify the results")
    
    # Show remaining records info
    if final_new_samples > 0:
        print(f"\n📋 Remaining NewSampleApplication records:")
        remaining = NewSampleApplication.objects.all()[:3]
        for i, record in enumerate(remaining, 1):
            print(f"   {i}. Sample App ID: {record.sample_application_id}")
            print(f"      Creator: {record.creator.username if record.creator else 'N/A'}")
            print(f"      Detected: {record.detected_at}")
            print()
        
        if final_new_samples > 3:
            print(f"   ... and {final_new_samples - 3} more records")
    else:
        print(f"\n📋 No records remaining in NewSampleApplication table")


def show_cleanup_preview():
    """
    Show what would be deleted without actually deleting.
    """
    print("👀 PREVIEW MODE: Showing what would be deleted")
    print("=" * 50)
    
    # Get counts
    total_new_samples = NewSampleApplication.objects.count()
    total_original_samples = SampleApplication.objects.count()
    
    print(f"📦 Current NewSampleApplication records: {total_new_samples}")
    print(f"📦 Current SampleApplication records: {total_original_samples}")
    
    if total_new_samples == 0:
        print("⚠️ No NewSampleApplication records found")
        return
    
    # Find migrated records
    original_sample_ids = set(
        SampleApplication.objects.values_list('sample_application_id', flat=True)
    )
    
    migrated_records = NewSampleApplication.objects.filter(
        sample_application_id__in=original_sample_ids
    )
    
    migrated_count = migrated_records.count()
    original_count = total_new_samples - migrated_count
    
    print(f"\n📊 Analysis:")
    print(f"   🔄 Migrated records (would be deleted): {migrated_count}")
    print(f"   ✨ Original 'new' records (would be kept): {original_count}")
    
    print(f"\n💡 Run with --confirm to actually perform the cleanup")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--preview':
        show_cleanup_preview()
    else:
        try:
            cleanup_migrated_samples()
        except Exception as e:
            print(f"❌ Cleanup failed: {e}")
            import traceback
            traceback.print_exc()
