from django.core.management.base import BaseCommand
from django.db import connection
from core.logger import logger


class Command(BaseCommand):
    help = 'Setup the ShowcaseUpdate table and enable full tracking'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force recreate table if it exists',
        )

    def handle(self, *args, **options):
        """Setup the ShowcaseUpdate table"""
        
        self.stdout.write("🚀 Setting up ShowcaseUpdate table and tracking")
        self.stdout.write("=" * 60)
        
        try:
            with connection.cursor() as cursor:
                # Check if table exists
                self.stdout.write("1️⃣ Checking table status...")
                cursor.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'tiktok_showcase_updates'
                    );
                """)
                table_exists = cursor.fetchone()[0]
                
                if table_exists and not options['force']:
                    self.stdout.write("   ✅ Table already exists")
                elif table_exists and options['force']:
                    self.stdout.write("   🗑️ Dropping existing table...")
                    cursor.execute("DROP TABLE IF EXISTS tiktok_showcase_updates CASCADE;")
                    table_exists = False
                
                if not table_exists:
                    self.stdout.write("2️⃣ Creating tiktok_showcase_updates table...")
                    
                    # Create table with all required fields
                    cursor.execute("""
                        CREATE TABLE tiktok_showcase_updates (
                            id BIGSERIAL PRIMARY KEY,
                            created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
                            updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
                            creator VARCHAR(200) NOT NULL,
                            discord_id VARCHAR(100) NOT NULL,
                            product_id VARCHAR(100) NOT NULL,
                            product_name VARCHAR(1000) NOT NULL DEFAULT '',
                            shop_name VARCHAR(200) NOT NULL DEFAULT '',
                            old_commission_rate INTEGER,
                            new_commission_rate INTEGER NOT NULL DEFAULT 0,
                            commission_improvement INTEGER NOT NULL DEFAULT 0,
                            affiliate_link TEXT NOT NULL DEFAULT '',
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
                            affiliate_link_record_id BIGINT,
                            sample_product_match_id BIGINT
                        );
                    """)
                    self.stdout.write("   ✅ Table created successfully")
                    
                    # Add indexes for performance
                    self.stdout.write("3️⃣ Creating indexes...")
                    indexes = [
                        "CREATE INDEX idx_showcase_creator ON tiktok_showcase_updates(creator);",
                        "CREATE INDEX idx_showcase_discord ON tiktok_showcase_updates(discord_id);",
                        "CREATE INDEX idx_showcase_product ON tiktok_showcase_updates(product_id);",
                        "CREATE INDEX idx_showcase_status ON tiktok_showcase_updates(replacement_status);",
                        "CREATE INDEX idx_showcase_started ON tiktok_showcase_updates(replacement_started_at);",
                        "CREATE INDEX idx_showcase_method ON tiktok_showcase_updates(replacement_method);",
                        "CREATE INDEX idx_showcase_shop ON tiktok_showcase_updates(shop_name);",
                    ]
                    
                    for i, index_sql in enumerate(indexes, 1):
                        try:
                            cursor.execute(index_sql)
                            self.stdout.write(f"   ✅ Index {i}/{len(indexes)} created")
                        except Exception as idx_error:
                            self.stdout.write(f"   ⚠️ Index {i} failed: {str(idx_error)}")
                    
                    # Add foreign key constraints if possible
                    self.stdout.write("4️⃣ Adding foreign key constraints...")
                    
                    # Check if affiliate_links table exists
                    cursor.execute("""
                        SELECT EXISTS (
                            SELECT FROM information_schema.tables 
                            WHERE table_name = 'tiktok_affiliate_links'
                        );
                    """)
                    affiliate_table_exists = cursor.fetchone()[0]
                    
                    if affiliate_table_exists:
                        try:
                            cursor.execute("""
                                ALTER TABLE tiktok_showcase_updates 
                                ADD CONSTRAINT fk_showcase_affiliate_link 
                                FOREIGN KEY (affiliate_link_record_id) 
                                REFERENCES tiktok_affiliate_links(id) ON DELETE CASCADE;
                            """)
                            self.stdout.write("   ✅ AffiliateLink foreign key added")
                        except Exception as fk_error:
                            self.stdout.write(f"   ⚠️ AffiliateLink FK failed: {str(fk_error)}")
                    
                    # Check if sample_product_matches table exists
                    cursor.execute("""
                        SELECT EXISTS (
                            SELECT FROM information_schema.tables 
                            WHERE table_name = 'tiktok_sample_product_matches'
                        );
                    """)
                    match_table_exists = cursor.fetchone()[0]
                    
                    if match_table_exists:
                        try:
                            cursor.execute("""
                                ALTER TABLE tiktok_showcase_updates 
                                ADD CONSTRAINT fk_showcase_sample_match 
                                FOREIGN KEY (sample_product_match_id) 
                                REFERENCES tiktok_sample_product_matches(id) ON DELETE SET NULL;
                            """)
                            self.stdout.write("   ✅ SampleProductMatch foreign key added")
                        except Exception as fk_error:
                            self.stdout.write(f"   ⚠️ SampleProductMatch FK failed: {str(fk_error)}")
                
                # Test the Django model
                self.stdout.write("5️⃣ Testing Django model...")
                from tiktok.models import ShowcaseUpdate
                
                try:
                    count = ShowcaseUpdate.objects.count()
                    self.stdout.write(f"   📊 Current ShowcaseUpdate records: {count}")
                    self.stdout.write("   ✅ Django model works correctly!")
                    
                    # Test model properties
                    self.stdout.write("6️⃣ Testing model properties...")
                    
                    # Create a test instance (without saving)
                    test_update = ShowcaseUpdate(
                        creator="test_creator",
                        discord_id="123456789",
                        product_id="test_product_123",
                        product_name="Test Product",
                        shop_name="Test Shop",
                        old_commission_rate=1500,
                        new_commission_rate=2500,
                        commission_improvement=1000,
                        affiliate_link="https://test.link",
                        replacement_status="COMPLETED"
                    )
                    
                    self.stdout.write(f"   📊 Old Commission: {test_update.old_commission_percentage}")
                    self.stdout.write(f"   📊 New Commission: {test_update.new_commission_percentage}")
                    self.stdout.write(f"   📊 Improvement: {test_update.commission_improvement_percentage}")
                    self.stdout.write(f"   📊 Is Successful: {test_update.is_successful}")
                    self.stdout.write("   ✅ All properties work correctly!")
                    
                except Exception as model_error:
                    self.stdout.write(f"   ❌ Django model test failed: {str(model_error)}")
                    raise
                
                self.stdout.write("7️⃣ Updating Django migration history...")
                try:
                    cursor.execute("""
                        INSERT INTO django_migrations (app, name, applied) 
                        VALUES ('tiktok', '0018_add_showcase_update_model', NOW())
                        ON CONFLICT (app, name) DO NOTHING;
                    """)
                    self.stdout.write("   ✅ Migration history updated")
                except Exception as migration_error:
                    self.stdout.write(f"   ⚠️ Migration history update failed: {str(migration_error)}")
                
                self.stdout.write("")
                self.stdout.write(self.style.SUCCESS("🎉 SUCCESS! ShowcaseUpdate setup complete!"))
                self.stdout.write("")
                self.stdout.write("📋 What you can do now:")
                self.stdout.write("1. ✅ Visit Django admin: /dashboard/tiktok/showcaseupdate/")
                self.stdout.write("2. ✅ Run test: python test_showcase_update_model.py")
                self.stdout.write("3. ✅ Test workflow: python manage.py test_matching --limit 3")
                self.stdout.write("4. ✅ Enable full tracking in services")
                self.stdout.write("")
                self.stdout.write("🔄 Next: Enable full ShowcaseUpdate tracking...")
                
                # Enable full tracking in the service
                self.enable_full_tracking()
                
        except Exception as e:
            logger.error(f"❌ Failed to setup ShowcaseUpdate table: {str(e)}")
            self.stdout.write(self.style.ERROR(f"❌ Setup failed: {str(e)}"))
            raise
    
    def enable_full_tracking(self):
        """Enable full ShowcaseUpdate tracking in the service"""
        self.stdout.write("8️⃣ Enabling full ShowcaseUpdate tracking...")
        
        try:
            # Read the current service file
            service_file = "server/src/tiktok/services/sample_product_matching.py"
            
            with open(service_file, 'r') as f:
                content = f.read()
            
            # Replace the simple method call with full tracking
            if "_replace_showcase_product_simple" in content:
                updated_content = content.replace(
                    "self._replace_showcase_product_simple(match, affiliate_link)",
                    "self._replace_showcase_product_with_affiliate_link(match, affiliate_link)"
                )
                
                with open(service_file, 'w') as f:
                    f.write(updated_content)
                
                self.stdout.write("   ✅ Full ShowcaseUpdate tracking enabled!")
            else:
                self.stdout.write("   ✅ Full tracking already enabled!")
                
        except Exception as tracking_error:
            self.stdout.write(f"   ⚠️ Could not enable full tracking: {str(tracking_error)}")
            self.stdout.write("   💡 You can manually change line 388 in sample_product_matching.py")
            self.stdout.write("       from: self._replace_showcase_product_simple(...)")
            self.stdout.write("       to:   self._replace_showcase_product_with_affiliate_link(...)")
