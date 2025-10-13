from django.core.management.base import BaseCommand
from django.db import connection, transaction
from core.logger import logger


class Command(BaseCommand):
    help = 'Create the tiktok_showcase_updates table manually'

    def handle(self, *args, **options):
        """Create the showcase updates table"""
        
        self.stdout.write("🔧 Creating tiktok_showcase_updates table")
        
        try:
            with connection.cursor() as cursor:
                # Check if table already exists
                self.stdout.write("📊 Checking if table exists...")
                cursor.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'tiktok_showcase_updates'
                    );
                """)
                table_exists = cursor.fetchone()[0]
                
                if table_exists:
                    self.stdout.write("   ✅ Table already exists")
                    return
                
                self.stdout.write("➕ Creating tiktok_showcase_updates table...")
                
                # Create the table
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
                        sample_product_match_id BIGINT,
                        CONSTRAINT fk_affiliate_link FOREIGN KEY (affiliate_link_record_id) 
                            REFERENCES tiktok_affiliate_links(id) ON DELETE CASCADE,
                        CONSTRAINT fk_sample_match FOREIGN KEY (sample_product_match_id) 
                            REFERENCES tiktok_sample_product_matches(id) ON DELETE SET NULL,
                        CONSTRAINT unique_affiliate_link_time UNIQUE (affiliate_link_record_id, replacement_started_at)
                    );
                """)
                
                self.stdout.write("📊 Creating indexes...")
                
                # Create indexes
                indexes = [
                    "CREATE INDEX idx_showcase_creator_discord ON tiktok_showcase_updates(creator, discord_id);",
                    "CREATE INDEX idx_showcase_product_status ON tiktok_showcase_updates(product_id, replacement_status);",
                    "CREATE INDEX idx_showcase_started_status ON tiktok_showcase_updates(replacement_started_at, replacement_status);",
                    "CREATE INDEX idx_showcase_shop_status ON tiktok_showcase_updates(shop_name, replacement_status);",
                    "CREATE INDEX idx_showcase_commission ON tiktok_showcase_updates(new_commission_rate, commission_improvement);",
                    "CREATE INDEX idx_showcase_method_status ON tiktok_showcase_updates(replacement_method, replacement_status);"
                ]
                
                for index_sql in indexes:
                    cursor.execute(index_sql)
                
                self.stdout.write("   ✅ All indexes created")
                
                # Update Django migration history
                self.stdout.write("📝 Updating Django migration history...")
                cursor.execute("""
                    INSERT INTO django_migrations (app, name, applied) 
                    VALUES ('tiktok', '0018_add_showcase_update_model', NOW())
                    ON CONFLICT (app, name) DO NOTHING;
                """)
                
                # Verify the table was created
                self.stdout.write("📊 Verifying table creation...")
                cursor.execute("""
                    SELECT column_name, data_type, is_nullable 
                    FROM information_schema.columns 
                    WHERE table_name = 'tiktok_showcase_updates' 
                    ORDER BY ordinal_position;
                """)
                
                columns = cursor.fetchall()
                self.stdout.write(f"   ✅ Table created with {len(columns)} columns:")
                for col in columns[:10]:  # Show first 10 columns
                    self.stdout.write(f"      • {col[0]}: {col[1]} (nullable: {col[2]})")
                if len(columns) > 10:
                    self.stdout.write(f"      ... and {len(columns) - 10} more columns")
                
                # Test the model
                self.stdout.write("🧪 Testing Django model...")
                from tiktok.models import ShowcaseUpdate
                
                count = ShowcaseUpdate.objects.count()
                self.stdout.write(f"   📊 Current ShowcaseUpdate records: {count}")
                
                self.stdout.write(
                    self.style.SUCCESS("🎉 SUCCESS! ShowcaseUpdate table created successfully!")
                )
                
                self.stdout.write("📋 Next Steps:")
                self.stdout.write("1. Test Django admin: /dashboard/tiktok/showcaseupdate/")
                self.stdout.write("2. Test the model: python test_showcase_update_model.py")
                self.stdout.write("3. Run matching workflow: python manage.py test_matching --limit 3")
                self.stdout.write("4. The ProgrammingError should be resolved!")
                
        except Exception as e:
            logger.error(f"❌ Failed to create showcase updates table: {str(e)}")
            self.stdout.write(
                self.style.ERROR(f"❌ Failed to create table: {str(e)}")
            )
            raise
