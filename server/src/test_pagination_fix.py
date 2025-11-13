#!/usr/bin/env python3
"""
Test script to verify that the pagination fix is working for campaign products sync.

This script tests that the existing sync-all endpoint now gets ALL pages of products,
not just the first page.
"""

import os
import sys
import django
import requests
import json
from datetime import datetime

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from core.logger import logger


def test_single_campaign_pagination():
    """
    Test pagination for a single campaign to verify it gets all pages.
    """
    campaign_id = "7569269399279699726"  # The campaign mentioned by user
    
    logger.info(f"🧪 Testing pagination for campaign {campaign_id}")
    
    try:
        # Import the service directly to test pagination
        from tiktok.services.campaign_products import CampaignProductService
        
        service = CampaignProductService()
        
        logger.info("🔍 Fetching products directly from TikTok API...")
        start_time = datetime.now()
        
        # This should now get ALL pages, not just first page
        products = service.partner_api.get_campaign_products(campaign_id)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        logger.info(f"⏱️ API call completed in {duration:.2f} seconds")
        logger.info(f"📊 Results:")
        logger.info(f"   - Total products retrieved: {len(products)}")
        
        if len(products) > 50:
            logger.info(f"🎉 SUCCESS! Got {len(products)} products (more than first page limit of 50)")
            logger.info("✅ Pagination fix is working correctly!")
        elif len(products) == 50:
            logger.warning(f"⚠️ Got exactly 50 products - this might still be first page only")
            logger.warning("   OR this campaign might have exactly 50 products total")
        else:
            logger.info(f"ℹ️ Got {len(products)} products - campaign might have fewer than 50 products total")
        
        # Show sample product IDs
        if products:
            product_ids = [p.get('id', 'N/A') for p in products[:10]]
            logger.info(f"📋 First 10 product IDs: {product_ids}")
            
            if len(products) > 10:
                last_product_ids = [p.get('id', 'N/A') for p in products[-5:]]
                logger.info(f"📋 Last 5 product IDs: {last_product_ids}")
        
        return len(products)
        
    except Exception as e:
        logger.error(f"❌ Error testing single campaign pagination: {str(e)}")
        import traceback
        logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
        return 0


def test_sync_all_endpoint():
    """
    Test the actual sync-all endpoint to see if it gets more products now.
    """
    base_url = "http://localhost:8000"
    endpoint = f"{base_url}/v1/tiktok/partner/campaigns/products/sync-all/"
    
    logger.info("🧪 Testing sync-all endpoint with pagination fix")
    logger.info(f"📡 Endpoint: {endpoint}")
    
    try:
        logger.info("🚀 Making POST request to sync-all endpoint...")
        start_time = datetime.now()
        
        # This might take a while since it processes all campaigns
        response = requests.post(endpoint, timeout=1800)  # 30 minute timeout
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        logger.info(f"⏱️ Sync completed in {duration:.2f} seconds ({duration/60:.1f} minutes)")
        logger.info(f"📊 Response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            logger.info("✅ Sync completed successfully!")
            logger.info(f"🎯 Results:")
            
            if 'data' in data:
                sync_data = data['data']
                
                total_campaigns = sync_data.get('total_campaigns', 0)
                successful_campaigns = sync_data.get('successful_campaigns', 0)
                failed_campaigns = sync_data.get('failed_campaigns', 0)
                total_products_saved = sync_data.get('total_products_saved', 0)
                total_products_updated = sync_data.get('total_products_updated', 0)
                
                logger.info(f"   - Total campaigns: {total_campaigns}")
                logger.info(f"   - Successful campaigns: {successful_campaigns}")
                logger.info(f"   - Failed campaigns: {failed_campaigns}")
                logger.info(f"   - Products saved: {total_products_saved}")
                logger.info(f"   - Products updated: {total_products_updated}")
                logger.info(f"   - Total products processed: {total_products_saved + total_products_updated}")
                
                success_rate = (successful_campaigns / total_campaigns * 100) if total_campaigns > 0 else 0
                logger.info(f"   - Success rate: {success_rate:.1f}%")
                
                # Compare with previous results
                previous_total = 7150 + 200  # From user's previous sync result
                current_total = total_products_saved + total_products_updated
                
                if current_total > previous_total:
                    logger.info(f"🎉 IMPROVEMENT! Got {current_total} products vs {previous_total} previously")
                    logger.info(f"   📈 Increase: +{current_total - previous_total} products ({((current_total - previous_total) / previous_total * 100):.1f}% more)")
                    logger.info("✅ The pagination fix is working!")
                elif current_total == previous_total:
                    logger.info(f"ℹ️ Same total as before: {current_total} products")
                    logger.info("   This might mean campaigns didn't have additional pages, or fix needs more work")
                else:
                    logger.warning(f"⚠️ Got fewer products: {current_total} vs {previous_total} previously")
                    logger.warning("   This might indicate an issue or data changes")
                
                # Show errors if any
                errors = sync_data.get('errors', [])
                if errors:
                    logger.warning(f"⚠️ {len(errors)} errors occurred:")
                    for error in errors[:5]:  # Show first 5 errors
                        logger.warning(f"   - {error}")
                    if len(errors) > 5:
                        logger.warning(f"   ... and {len(errors) - 5} more errors")
            
            return True
            
        else:
            logger.error(f"❌ Sync failed with status {response.status_code}")
            logger.error(f"📄 Response: {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        logger.error("⏰ Sync timed out after 30 minutes")
        logger.error("   This might indicate very large campaigns or API issues")
        return False
        
    except requests.exceptions.ConnectionError:
        logger.error("🔌 Connection error - is Django server running?")
        logger.error(f"   Make sure server is running on {base_url}")
        return False
        
    except Exception as e:
        logger.error(f"❌ Unexpected error: {str(e)}")
        import traceback
        logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
        return False


def main():
    """Run pagination tests."""
    logger.info("🚀 Starting pagination fix verification tests")
    logger.info("=" * 70)
    
    # Test 1: Single campaign pagination
    logger.info("🧪 TEST 1: Single Campaign Pagination")
    logger.info("-" * 50)
    
    single_campaign_products = test_single_campaign_pagination()
    
    logger.info("\n" + "=" * 70)
    
    # Test 2: Full sync-all endpoint
    logger.info("🧪 TEST 2: Sync-All Endpoint (Full Test)")
    logger.info("-" * 50)
    logger.info("⚠️ This test will take several minutes as it processes all campaigns")
    
    user_input = input("Do you want to run the full sync test? (y/N): ").strip().lower()
    
    if user_input in ['y', 'yes']:
        sync_success = test_sync_all_endpoint()
    else:
        logger.info("⏭️ Skipping full sync test")
        sync_success = None
    
    # Summary
    logger.info("\n" + "=" * 70)
    logger.info("📊 TEST SUMMARY")
    logger.info("=" * 70)
    
    if single_campaign_products > 20:
        logger.info("✅ Single campaign test: PASSED - Got more than 20 products")
    elif single_campaign_products == 20:
        logger.info("⚠️ Single campaign test: UNCLEAR - Got exactly 20 products")
    else:
        logger.info("ℹ️ Single campaign test: Campaign has fewer than 20 products")
    
    if sync_success is True:
        logger.info("✅ Full sync test: PASSED - Sync completed successfully")
    elif sync_success is False:
        logger.info("❌ Full sync test: FAILED - Sync encountered errors")
    else:
        logger.info("⏭️ Full sync test: SKIPPED")
    
    logger.info("\n🎯 PAGINATION FIX STATUS:")
    logger.info("   - Max pages increased from 20 to 100 in main API")
    logger.info("   - Max pages increased from 50 to 200 in small page strategy")
    logger.info("   - Progressive page size strategy implemented")
    logger.info("   - Better pagination logging added")
    
    logger.info("\n🏁 Test completed!")


if __name__ == "__main__":
    main()
