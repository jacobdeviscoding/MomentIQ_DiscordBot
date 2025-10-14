"""
Database utility functions for managing table data and sequences.
"""
from django.db import connection, transaction
from django.conf import settings
from core.logger import logger


def truncate_table_with_sequence_reset(model_class):
    """
    Truncate a table and reset its auto-increment sequence.
    
    Args:
        model_class: Django model class to truncate
        
    Returns:
        int: Number of records that were deleted
    """
    table_name = model_class._meta.db_table
    record_count = model_class.objects.count()
    
    logger.info(f"🗑️ Truncating table {table_name} ({record_count} records)")
    
    try:
        with connection.cursor() as cursor:
            db_engine = settings.DATABASES['default']['ENGINE']
            
            if 'sqlite' in db_engine:
                # SQLite doesn't support TRUNCATE, use DELETE + sequence reset
                cursor.execute(f"DELETE FROM {table_name};")
                cursor.execute(f"DELETE FROM sqlite_sequence WHERE name='{table_name}';")
            elif 'postgresql' in db_engine:
                # PostgreSQL TRUNCATE with sequence reset
                cursor.execute(f"TRUNCATE TABLE {table_name} RESTART IDENTITY CASCADE;")
            elif 'mysql' in db_engine:
                # MySQL TRUNCATE automatically resets AUTO_INCREMENT
                cursor.execute(f"TRUNCATE TABLE {table_name};")
            else:
                # Fallback: regular DELETE
                logger.warning(f"⚠️ Unknown database engine: {db_engine}. Using DELETE instead of TRUNCATE.")
                model_class.objects.all().delete()
                
        logger.info(f"✅ Table {table_name} truncated successfully")
        return record_count
        
    except Exception as e:
        logger.error(f"❌ Failed to truncate table {table_name}: {e}")
        # Fallback to regular delete
        logger.info(f"🔄 Falling back to regular DELETE for {table_name}")
        model_class.objects.all().delete()
        return record_count


def reset_sequence_for_model(model_class):
    """
    Reset the auto-increment sequence for a model to start from 1.
    
    Args:
        model_class: Django model class
    """
    table_name = model_class._meta.db_table
    
    try:
        with connection.cursor() as cursor:
            db_engine = settings.DATABASES['default']['ENGINE']
            
            if 'sqlite' in db_engine:
                cursor.execute(f"DELETE FROM sqlite_sequence WHERE name='{table_name}';")
            elif 'postgresql' in db_engine:
                cursor.execute(f"ALTER SEQUENCE {table_name}_id_seq RESTART WITH 1;")
            elif 'mysql' in db_engine:
                cursor.execute(f"ALTER TABLE {table_name} AUTO_INCREMENT = 1;")
            else:
                logger.warning(f"⚠️ Unknown database engine: {db_engine}. Sequence reset skipped.")
                
        logger.info(f"✅ Sequence reset for {table_name}")
        
    except Exception as e:
        logger.warning(f"⚠️ Failed to reset sequence for {table_name}: {e}")


@transaction.atomic
def clear_and_reset_tables(*model_classes):
    """
    Clear multiple tables and reset their sequences in the correct order.

    Args:
        *model_classes: Django model classes to clear (in dependency order)

    Returns:
        dict: Statistics about the operation
    """
    stats = {}

    logger.info(f"🗑️ Clearing {len(model_classes)} tables with sequence reset")

    for model_class in model_classes:
        table_name = model_class._meta.db_table
        record_count = truncate_table_with_sequence_reset(model_class)
        stats[table_name] = record_count

    logger.info(f"✅ All tables cleared. Total records removed: {sum(stats.values())}")
    return stats


def clear_and_reset_all_tiktok_tables():
    """
    Clear all TikTok-related tables (campaigns, campaign products, showcase products)
    and reset their sequences. This is used for the daily sync workflow.

    Returns:
        dict: Statistics about the operation
    """
    from tiktok.models import Campaign, CampaignProduct, ShowcaseProduct

    logger.info("🗑️ Clearing ALL TikTok tables (campaigns, campaign products, showcase products)")

    # Clear in dependency order: child tables first, then parent tables
    stats = clear_and_reset_tables(
        CampaignProduct,  # Has foreign key to Campaign
        ShowcaseProduct,  # Has foreign key to TTCreator
        Campaign          # Parent table
    )

    logger.info(f"✅ All TikTok tables cleared and sequences reset")
    return stats


def clear_and_reset_showcase_products():
    """
    Clear only showcase products table and reset its sequence.
    Used for showcase-only sync operations.

    Returns:
        dict: Statistics about the operation
    """
    from tiktok.models import ShowcaseProduct

    logger.info("🗑️ Clearing showcase products table with sequence reset")
    stats = clear_and_reset_tables(ShowcaseProduct)
    logger.info(f"✅ Showcase products table cleared and sequence reset")
    return stats
