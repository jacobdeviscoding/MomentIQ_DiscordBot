#!/usr/bin/env python
"""
Script to create Django migration for adding discord_username field to TTCreator model
"""
import os
import sys
import django

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from django.core.management import call_command

def create_migration():
    """Create migration for discord_username field"""
    print("Creating migration for discord_username field...")
    
    try:
        # Create migration
        call_command('makemigrations', 'tiktok', '--name', 'add_discord_username_to_ttcreator')
        print("✅ Migration created successfully!")
        
        print("\nTo apply the migration, run:")
        print("python manage.py migrate")
        
    except Exception as e:
        print(f"❌ Error creating migration: {e}")

if __name__ == "__main__":
    create_migration()
