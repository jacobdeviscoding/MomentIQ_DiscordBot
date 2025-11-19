#!/usr/bin/env python3
"""
Test script for the Campaign Admin Product Count feature.

This script tests:
1. Campaign admin display methods
2. Product count display formatting
3. Admin action functionality
"""

import os
import sys
import django

# Add the server directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tiktok.models import Campaign, CampaignProduct
from tiktok.admin import CampaignAdmin
from core.logger import logger


def test_admin_product_count_display():
    """Test the admin product count display methods."""
    logger.info("🧪 Testing Campaign Admin Product Count Display")
    
    # Get some campaigns
    campaigns = Campaign.objects.all()[:5]
    
    if not campaigns.exists():
        logger.warning("⚠️ No campaigns found for testing")
        return
    
    logger.info(f"📋 Testing with {campaigns.count()} campaigns")
    
    # Create admin instance
    admin_instance = CampaignAdmin(Campaign, None)
    
    # Test product count display for each campaign
    for campaign in campaigns:
        # Get actual product count
        actual_count = CampaignProduct.objects.filter(campaign_id=campaign.campaign_id).count()
        
        # Update the campaign's product count if needed
        if campaign.product_count != actual_count:
            campaign.product_count = actual_count
            campaign.save(update_fields=['product_count'])
            logger.info(f"🔄 Updated campaign {campaign.campaign_id} product count: {actual_count}")
        
        # Test the display method
        display_result = admin_instance.product_count_display(campaign)
        
        logger.info(f"✅ Campaign {campaign.campaign_id} ({campaign.name[:30]}...)")
        logger.info(f"   📊 Product count: {campaign.product_count}")
        logger.info(f"   🎨 Display: {display_result}")
        
        # Verify display formatting
        if campaign.product_count == 0:
            assert "📭 0 products" in display_result
        elif campaign.product_count < 100:
            assert f"📦 {campaign.product_count} products" in display_result
        else:
            assert "📦" in display_result and "products" in display_result
    
    logger.info("🎉 Admin product count display testing completed!")


def test_admin_list_display():
    """Test that the admin list display includes product count."""
    logger.info("🧪 Testing Campaign Admin List Display Configuration")
    
    admin_instance = CampaignAdmin(Campaign, None)
    
    # Check that product_count_display is in list_display
    assert "product_count_display" in admin_instance.list_display
    logger.info("✅ product_count_display is in list_display")
    
    # Check that it's in readonly_fields
    assert "product_count_display" in admin_instance.readonly_fields
    logger.info("✅ product_count_display is in readonly_fields")
    
    # Check that update_product_counts action exists
    assert "update_product_counts" in admin_instance.actions
    logger.info("✅ update_product_counts action is available")
    
    logger.info("🎉 Admin configuration testing completed!")


if __name__ == "__main__":
    test_admin_product_count_display()
    test_admin_list_display()
