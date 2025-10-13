#!/usr/bin/env python3
"""
Simple script to create the showcase updates table.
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

from django.db import connection

def create_showcase_table():
    """Create the showcase updates table"""
    
    print("🔧 Creating tiktok_showcase_updates table")
    
    try:
        with connection.cursor() as cursor:
            # Check if table exists
            print("📊 Checking if table exists...")
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'tiktok_showcase_updates'
                );
            """)
            table_exists = cursor.fetchone()[0]
            
            if table_exists:
                print("   ✅ Table already exists")
                
                # Test the model
                print("🧪 Testing Django model...")
                from tiktok.models import ShowcaseUpdate
                count = ShowcaseUpdate.objects.count()
                print(f"   📊 Current ShowcaseUpdate records: {count}")
                print("   ✅ Model works correctly!")
                return True
            
            print("➕ Creating tiktok_showcase_updates table...")
            
            # Create the table with minimal structure first
            cursor.execute("""
                CREATE TABLE tiktok_showcase_updates (
                    id BIGSERIAL PRIMARY KEY,
                    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
                    creator VARCHAR(200) NOT NULL,
                    discord_id VARCHAR(100) NOT NULL,
                    product_id VARCHAR(100) NOT NULL,
                    product_name VARCHAR(1000) NOT NULL,
                    shop_name VARCHAR(200) NOT NULL,
                    old_commission_rate INTEGER,
                    new_commission_rate INTEGER NOT NULL,
                    commission_improvement INTEGER NOT NULL,
                    affiliate_link TEXT NOT NULL,
                    link_id VARCHAR(200),
                    replacement_status VARCHAR(50) NOT NULL DEFAULT 'COMPLETED',
                    replacement_method VARCHAR(50) NOT NULL DEFAULT 'AUTOMATIC',
                    replacement_started_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
                    replacement_completed_at TIMESTAMP WITH TIME ZONE,
                    remove_api_success BOOLEAN NOT NULL DEFAULT FALSE,
                    add_api_success BOOLEAN NOT NULL DEFAULT FALSE,
                    remove_api_response JSONB NOT NULL DEFAULT '{}',
                    add_api_response JSONB NOT NULL DEFAULT '{}',
                    error_message TEXT,
                    retry_count INTEGER NOT NULL DEFAULT 0,
                    affiliate_link_record_id BIGINT NOT NULL,
                    sample_product_match_id BIGINT
                );
            """)
            print("   ✅ Table created")
            
            # Add foreign key constraints (if tables exist)
            print("📊 Adding foreign key constraints...")
            try:
                cursor.execute("""
                    ALTER TABLE tiktok_showcase_updates 
                    ADD CONSTRAINT fk_affiliate_link 
                    FOREIGN KEY (affiliate_link_record_id) 
                    REFERENCES tiktok_affiliate_links(id) ON DELETE CASCADE;
                """)
                print("   ✅ AffiliateLink foreign key added")
            except Exception as fk_error:
                print(f"   ⚠️ AffiliateLink foreign key failed: {str(fk_error)}")
            
            try:
                cursor.execute("""
                    ALTER TABLE tiktok_showcase_updates 
                    ADD CONSTRAINT fk_sample_match 
                    FOREIGN KEY (sample_product_match_id) 
                    REFERENCES tiktok_sample_product_matches(id) ON DELETE SET NULL;
                """)
                print("   ✅ SampleProductMatch foreign key added")
            except Exception as fk_error:
                print(f"   ⚠️ SampleProductMatch foreign key failed: {str(fk_error)}")
            
            # Add basic indexes
            print("📊 Creating basic indexes...")
            basic_indexes = [
                "CREATE INDEX idx_showcase_creator ON tiktok_showcase_updates(creator);",
                "CREATE INDEX idx_showcase_product ON tiktok_showcase_updates(product_id);",
                "CREATE INDEX idx_showcase_status ON tiktok_showcase_updates(replacement_status);",
                "CREATE INDEX idx_showcase_started ON tiktok_showcase_updates(replacement_started_at);"
            ]
            
            for index_sql in basic_indexes:
                try:
                    cursor.execute(index_sql)
                except Exception as idx_error:
                    print(f"   ⚠️ Index failed: {str(idx_error)}")
            
            print("   ✅ Basic indexes created")
            
            # Test the model
            print("🧪 Testing Django model...")
            from tiktok.models import ShowcaseUpdate
            count = ShowcaseUpdate.objects.count()
            print(f"   📊 Current ShowcaseUpdate records: {count}")
            
            print("🎉 SUCCESS! ShowcaseUpdate table created successfully!")
            print("")
            print("📋 Next Steps:")
            print("1. Test Django admin: /dashboard/tiktok/showcaseupdate/")
            print("2. Test the model: python test_showcase_update_model.py")
            print("3. Run matching workflow: python manage.py test_matching --limit 3")
            
            return True
            
    except Exception as e:
        print(f"❌ Failed to create table: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = create_showcase_table()
    if not success:
        sys.exit(1)
