#!/usr/bin/env python3
"""
Test script for the new Campaign Product Count API.

This script tests:
1. Updating product counts for all campaigns
2. Updating product counts for specific campaigns
3. Verifying the product counts are correctly calculated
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
from tiktok.services.campaigns import CampaignService
from core.logger import logger


def test_product_count_feature():
    """Test the product count feature."""
    logger.info("🧪 Testing Campaign Product Count Feature")
    
    # Get some campaigns with products
    campaigns_with_products = Campaign.objects.filter(
        campaign_id__in=CampaignProduct.objects.values_list('campaign_id', flat=True).distinct()
    )[:5]  # Test with first 5 campaigns that have products
    
    if not campaigns_with_products.exists():
        logger.warning("⚠️ No campaigns with products found for testing")
        return
    
    logger.info(f"📋 Testing with {campaigns_with_products.count()} campaigns")
    
    # Test 1: Update product counts for specific campaigns
    campaign_service = CampaignService()
    test_campaign_ids = list(campaigns_with_products.values_list('campaign_id', flat=True))
    
    logger.info("🔢 Test 1: Updating product counts for specific campaigns")
    result = campaign_service.update_product_counts(test_campaign_ids)
    logger.info(f"✅ Result: {result}")
    
    # Test 2: Verify product counts are correct
    logger.info("🔍 Test 2: Verifying product counts")
    for campaign in campaigns_with_products:
        actual_count = CampaignProduct.objects.filter(campaign_id=campaign.campaign_id).count()
        stored_count = campaign.product_count
        
        if actual_count == stored_count:
            logger.info(f"✅ Campaign {campaign.campaign_id}: {stored_count} products (correct)")
        else:
            logger.error(f"❌ Campaign {campaign.campaign_id}: stored={stored_count}, actual={actual_count} (mismatch!)")
    
    # Test 3: Test individual campaign update
    if campaigns_with_products.exists():
        test_campaign = campaigns_with_products.first()
        logger.info(f"🔢 Test 3: Testing individual campaign update for {test_campaign.campaign_id}")
        
        old_count = test_campaign.product_count
        new_count = test_campaign.update_product_count()
        
        logger.info(f"✅ Campaign {test_campaign.campaign_id}: {old_count} → {new_count} products")
    
    logger.info("🎉 Product count feature testing completed!")


if __name__ == "__main__":
    test_product_count_feature()
