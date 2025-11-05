#!/usr/bin/env python3
"""
Emergency fix script to add the calculated_commission_rate column.
This script connects directly to PostgreSQL and runs the SQL fix.
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor


def get_database_connection():
    """Get database connection from environment variables."""
    try:
        # Try to get database URL from environment
        database_url = os.environ.get('DATABASE_URL')
        if database_url:
            return psycopg2.connect(database_url)
        
        # Fallback to individual environment variables
        conn = psycopg2.connect(
            host=os.environ.get('DB_HOST', 'localhost'),
            port=os.environ.get('DB_PORT', '5432'),
            database=os.environ.get('DB_NAME', 'postgres'),
            user=os.environ.get('DB_USER', 'postgres'),
            password=os.environ.get('DB_PASSWORD', '')
        )
        return conn
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("\n💡 Make sure these environment variables are set:")
        print("   - DATABASE_URL (or)")
        print("   - DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD")
        return None


def run_sql_file(conn, sql_file_path):
    """Run SQL commands from a file."""
    try:
        with open(sql_file_path, 'r') as file:
            sql_content = file.read()
        
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            # Execute the SQL
            cursor.execute(sql_content)
            
            # Fetch any results
            try:
                results = cursor.fetchall()
                if results:
                    print("\n📊 SQL Results:")
                    for row in results:
                        print(f"   {dict(row)}")
            except psycopg2.ProgrammingError:
                # No results to fetch (normal for DDL statements)
                pass
        
        conn.commit()
        return True
        
    except Exception as e:
        print(f"❌ SQL execution failed: {e}")
        conn.rollback()
        return False


def main():
    """Main function to run the emergency fix."""
    print("🚨 EMERGENCY FIX: Adding calculated_commission_rate column")
    print("=" * 60)
    
    # Get database connection
    conn = get_database_connection()
    if not conn:
        return False
    
    try:
        # Run the emergency fix SQL
        sql_file = 'emergency_fix_commission_column.sql'
        
        if not os.path.exists(sql_file):
            print(f"❌ SQL file not found: {sql_file}")
            print("   Make sure you're running this from the server/src directory")
            return False
        
        print(f"🔄 Running SQL fix from {sql_file}...")
        
        if run_sql_file(conn, sql_file):
            print("\n✅ EMERGENCY FIX COMPLETED SUCCESSFULLY!")
            print("\n📋 What was done:")
            print("   ✅ Added calculated_commission_rate column")
            print("   ✅ Populated existing records with calculated rates")
            print("   ✅ Created database index for performance")
            print("   ✅ Marked Django migration as applied")
            print("\n🎯 Next steps:")
            print("   1. Check the dashboard - it should work now!")
            print("   2. Test campaign products sync")
            print("   3. Verify commission rate calculations")
            return True
        else:
            print("\n❌ EMERGENCY FIX FAILED!")
            return False
            
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False
        
    finally:
        conn.close()


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
