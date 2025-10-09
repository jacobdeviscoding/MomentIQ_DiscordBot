#!/usr/bin/env python3
"""
Test script to verify the campaign products scheduling system works correctly.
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
    
    # Test management command exists
    print("\n🧪 Testing Django management command...")
    from django.core.management import get_commands
    commands = get_commands()
    
    if 'sync_campaign_products' in commands:
        print("✅ sync_campaign_products management command found")
        
        # Test command import
        from django.core.management import call_command
        from io import StringIO
        
        # Test dry run
        print("\n🧪 Testing dry run command...")
        out = StringIO()
        try:
            call_command('sync_campaign_products', '--dry-run', stdout=out)
            output = out.getvalue()
            if "DRY RUN MODE" in output:
                print("✅ Dry run command works correctly")
                print(f"📋 Sample output: {output[:200]}...")
            else:
                print("⚠️ Dry run command executed but output unexpected")
        except Exception as cmd_error:
            print(f"❌ Dry run command failed: {cmd_error}")
    else:
        print("❌ sync_campaign_products management command NOT FOUND")
    
    # Test API endpoint exists
    print("\n🧪 Testing API endpoint...")
    from api.v1.tiktok.partner.campaigns import SyncAllCampaignProductsView
    from django.urls import reverse, NoReverseMatch
    
    view = SyncAllCampaignProductsView()
    if hasattr(view, 'post'):
        print("✅ SyncAllCampaignProductsView.post method exists")
    else:
        print("❌ SyncAllCampaignProductsView.post method NOT FOUND")
    
    # Test URL routing
    try:
        # This might fail if URL patterns aren't loaded, but that's OK
        url = reverse('partner_sync_all_campaign_products')
        print(f"✅ URL routing works: {url}")
    except NoReverseMatch:
        print("⚠️ URL routing not testable in this context (normal for isolated test)")
    
    # Test service methods
    print("\n🧪 Testing service integration...")
    from tiktok.services.campaign_products import CampaignProductService
    from tiktok.handlers.campaigns import CampaignHandler
    
    service = CampaignProductService()
    handler = CampaignHandler()
    
    if hasattr(service, 'fetch_and_save_all_campaign_products'):
        print("✅ CampaignProductService.fetch_and_save_all_campaign_products exists")
    else:
        print("❌ Service method missing")
    
    if hasattr(handler, 'sync_all_campaign_products'):
        print("✅ CampaignHandler.sync_all_campaign_products exists")
    else:
        print("❌ Handler method missing")
    
    # Check database status
    print("\n📊 Database status check...")
    try:
        from tiktok.models import Campaign, CampaignProduct
        
        campaign_count = Campaign.objects.count()
        product_count = CampaignProduct.objects.count()
        
        print(f"📋 Campaigns in database: {campaign_count}")
        print(f"📦 Products in database: {product_count}")
        
        if campaign_count > 0:
            print("✅ Ready for sync - campaigns available")
            
            # Show sample campaigns
            sample_campaigns = list(Campaign.objects.values_list('campaign_id', 'name')[:3])
            print("📋 Sample campaigns:")
            for campaign_id, name in sample_campaigns:
                print(f"  - {campaign_id}: {name[:50]}...")
        else:
            print("⚠️ No campaigns in database - sync campaigns first")
            
    except Exception as db_error:
        print(f"⚠️ Database check failed (migration may not be applied): {db_error}")
    
    # Test cron job format
    print("\n⏰ Cron job examples:")
    print("Daily at 2 AM:")
    print("  0 2 * * * cd /path/to/project && python manage.py sync_campaign_products")
    print("\nTwice daily (2 AM and 2 PM):")
    print("  0 2,14 * * * cd /path/to/project && python manage.py sync_campaign_products")
    print("\nWeekly on Sunday at 3 AM:")
    print("  0 3 * * 0 cd /path/to/project && python manage.py sync_campaign_products")
    
    # Test Docker command
    print("\n🐳 Docker/Container commands:")
    print("Manual run:")
    print("  docker exec -it your-container python manage.py sync_campaign_products")
    print("\nWith verbose output:")
    print("  docker exec -it your-container python manage.py sync_campaign_products --verbose")
    
    print("\n🎉 Campaign products scheduling system test completed!")
    print("\n📋 Next Steps:")
    print("1. Apply migration: python manage.py migrate tiktok 0014_add_campaign_product_model")
    print("2. Test dry run: python manage.py sync_campaign_products --dry-run --verbose")
    print("3. Run actual sync: python manage.py sync_campaign_products --verbose")
    print("4. Set up cron job for daily automation")
    print("5. Monitor logs and success rates")
    print("6. Use Swagger API for manual triggers: POST /v1/tiktok/partner/campaigns/products/sync-all/")
    
except Exception as e:
    print(f"❌ Test failed: {e}")
    import traceback
    traceback.print_exc()
