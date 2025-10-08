#!/usr/bin/env python3
"""
Test script to verify migration dependencies are correct.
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
    
    # Test migration dependencies
    print("\n🧪 Testing migration dependencies...")
    from django.db.migrations.loader import MigrationLoader
    from django.db import connection
    
    loader = MigrationLoader(connection)
    
    # Check if our campaign migration is in the graph
    campaign_migration_key = ('tiktok', '0013_add_campaign_model')
    
    if campaign_migration_key in loader.graph.nodes:
        print("✅ Campaign migration found in migration graph")
        
        # Check dependencies
        migration_node = loader.graph.nodes[campaign_migration_key]
        dependencies = migration_node.dependencies
        print(f"📋 Migration dependencies: {dependencies}")
        
        # Verify all dependencies exist
        for dep in dependencies:
            if dep in loader.graph.nodes:
                print(f"  ✅ Dependency {dep} exists")
            else:
                print(f"  ❌ Dependency {dep} NOT FOUND")
                
    else:
        print("❌ Campaign migration not found in migration graph")
    
    # List all tiktok migrations
    print("\n📋 All TikTok migrations:")
    tiktok_migrations = [key for key in loader.graph.nodes.keys() if key[0] == 'tiktok']
    tiktok_migrations.sort(key=lambda x: x[1])
    
    for migration in tiktok_migrations:
        print(f"  - {migration[1]}")
    
    print("\n🎉 Migration dependency check completed!")
    
except Exception as e:
    print(f"❌ Migration test failed: {e}")
    import traceback
    traceback.print_exc()
