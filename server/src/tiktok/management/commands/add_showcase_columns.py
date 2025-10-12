from django.core.management.base import BaseCommand
from django.db import connection, transaction
from core.logger import logger


class Command(BaseCommand):
    help = 'Add showcase tracking columns to AffiliateLink model'

    def handle(self, *args, **options):
        """Add the missing showcase tracking columns"""
        
        self.stdout.write("🔧 Adding showcase tracking columns to tiktok_affiliate_links table")
        
        try:
            with connection.cursor() as cursor:
                # Check if columns already exist
                self.stdout.write("📊 Checking existing columns...")
                cursor.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'tiktok_affiliate_links' 
                    AND column_name IN ('used_in_showcase', 'showcase_updated_at')
                """)
                existing_columns = [row[0] for row in cursor.fetchall()]
                
                self.stdout.write(f"   Existing showcase columns: {existing_columns}")
                
                # Add used_in_showcase column if it doesn't exist
                if 'used_in_showcase' not in existing_columns:
                    self.stdout.write("➕ Adding used_in_showcase column...")
                    cursor.execute("""
                        ALTER TABLE tiktok_affiliate_links 
                        ADD COLUMN used_in_showcase BOOLEAN NOT NULL DEFAULT FALSE
                    """)
                    self.stdout.write("   ✅ used_in_showcase column added")
                else:
                    self.stdout.write("   ✅ used_in_showcase column already exists")
                
                # Add showcase_updated_at column if it doesn't exist
                if 'showcase_updated_at' not in existing_columns:
                    self.stdout.write("➕ Adding showcase_updated_at column...")
                    cursor.execute("""
                        ALTER TABLE tiktok_affiliate_links 
                        ADD COLUMN showcase_updated_at TIMESTAMP NULL
                    """)
                    self.stdout.write("   ✅ showcase_updated_at column added")
                else:
                    self.stdout.write("   ✅ showcase_updated_at column already exists")
                
                # Verify the columns were added
                self.stdout.write("📊 Verifying columns...")
                cursor.execute("""
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns 
                    WHERE table_name = 'tiktok_affiliate_links' 
                    AND column_name IN ('used_in_showcase', 'showcase_updated_at')
                    ORDER BY column_name
                """)
                
                columns = cursor.fetchall()
                
                if len(columns) >= 2:
                    self.stdout.write("   ✅ Both columns verified:")
                    for col in columns:
                        self.stdout.write(f"      • {col[0]}: {col[1]} (nullable: {col[2]}, default: {col[3]})")
                else:
                    self.stdout.write(f"   ❌ Only {len(columns)} columns found, expected 2")
                    return
                
                # Test Django model
                self.stdout.write("🧪 Testing Django model...")
                from tiktok.models import AffiliateLink
                
                total_links = AffiliateLink.objects.count()
                showcase_links = AffiliateLink.objects.filter(used_in_showcase=True).count()
                
                self.stdout.write(f"   📊 Total affiliate links: {total_links}")
                self.stdout.write(f"   📊 Links used in showcase: {showcase_links}")
                
                # Update migration history
                self.stdout.write("📝 Updating Django migration history...")
                cursor.execute("""
                    SELECT id FROM django_migrations 
                    WHERE app = 'tiktok' AND name = '0017_add_showcase_tracking_to_affiliate_links'
                """)
                
                if not cursor.fetchone():
                    cursor.execute("""
                        INSERT INTO django_migrations (app, name, applied) 
                        VALUES ('tiktok', '0017_add_showcase_tracking_to_affiliate_links', NOW())
                    """)
                    self.stdout.write("   ✅ Migration recorded in django_migrations table")
                else:
                    self.stdout.write("   ✅ Migration already recorded")
                
                self.stdout.write(
                    self.style.SUCCESS("🎉 SUCCESS! Showcase tracking columns added successfully!")
                )
                
                self.stdout.write("📋 Next Steps:")
                self.stdout.write("1. Test Django admin: /dashboard/tiktok/affiliatelink/")
                self.stdout.write("2. Test automatic workflow: python test_automatic_workflow.py")
                self.stdout.write("3. The ProgrammingError should be resolved!")
                
        except Exception as e:
            logger.error(f"❌ Failed to add showcase columns: {str(e)}")
            self.stdout.write(
                self.style.ERROR(f"❌ Failed to add showcase columns: {str(e)}")
            )
            raise
