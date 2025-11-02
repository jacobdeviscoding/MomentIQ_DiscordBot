from typing import List, Dict, Any, Optional
import json
import re
import time
from django.db import transaction
from django.utils import timezone
from core.logger import logger
from tiktok.models import CampaignProduct, Campaign
from integration.tiktok import PartnerAPI
from utils.api_retry import retry_tiktok_campaign_products_call, CircuitBreakerError, get_circuit_breaker_status


class CampaignProductService:
    """
    Service class for managing TikTok campaign products.

    Handles saving, updating, and querying campaign products from the TikTok Partner API.
    """

    # Simple in-memory blacklist for campaigns that consistently fail on first page
    # In production, this could be moved to Redis or database
    PROBLEMATIC_CAMPAIGNS = {
        # Add campaigns that consistently fail on first page
        # Format: campaign_id -> failure_count
    }

    def __init__(self):
        self.partner_api = PartnerAPI()

    def _sanitize_json_data(self, data: Any) -> Any:
        """
        Recursively sanitize JSON data to remove null bytes (\u0000) that cause PostgreSQL errors.

        Args:
            data: The data to sanitize (dict, list, str, or other)

        Returns:
            Sanitized data with null bytes removed
        """
        if isinstance(data, dict):
            return {key: self._sanitize_json_data(value) for key, value in data.items()}
        elif isinstance(data, list):
            return [self._sanitize_json_data(item) for item in data]
        elif isinstance(data, str):
            # Remove null bytes and other problematic Unicode characters
            return re.sub(r'[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]', '', data)
        else:
            return data
    
    def save_products_from_api(
        self, 
        campaign_id: str, 
        products_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Save or update campaign products from TikTok API response.
        
        Args:
            campaign_id: The campaign ID these products belong to
            products_data: List of product dictionaries from TikTok API
            
        Returns:
            Dict with save statistics
        """
        if not products_data:
            return {
                "saved_count": 0,
                "updated_count": 0,
                "skipped_count": 0,
                "errors": []
            }
        
        saved_count = 0
        updated_count = 0
        skipped_count = 0
        errors = []
        
        logger.info(f"💾 Processing {len(products_data)} products for campaign {campaign_id}")
        
        with transaction.atomic():
            for product_data in products_data:
                try:
                    product_id = product_data.get('id')
                    if not product_id:
                        logger.warning(f"⚠️ Product missing 'id' field, skipping: {product_data}")
                        skipped_count += 1
                        continue
                    
                    # Extract category information
                    category = product_data.get('category', {})
                    category_id = category.get('id') if category else None
                    category_name = category.get('name') if category else None
                    
                    # Extract pricing information
                    lowest_price = product_data.get('lowest_price', {})
                    highest_price = product_data.get('highest_price', {})
                    
                    # Sanitize JSON data to prevent null byte errors
                    sanitized_product_data = self._sanitize_json_data(product_data)
                    sanitized_sku_info = self._sanitize_json_data(product_data.get('sku_information_list'))

                    # Prepare the product data
                    product_fields = {
                        'campaign_id': campaign_id,
                        'name': product_data.get('name', '')[:1000],  # Truncate to field limit
                        'shop_name': product_data.get('shop_name', '')[:200],
                        'main_image_url': product_data.get('main_image_url'),
                        'product_description': self._sanitize_json_data(product_data.get('product_description')),
                        'category_id': category_id,
                        'category_name': category_name[:200] if category_name else None,
                        'review_status': product_data.get('review_status', 'UNKNOWN'),
                        'is_available': product_data.get('is_available', True),
                        'lowest_price_amount': lowest_price.get('amount') if lowest_price else None,
                        'lowest_price_currency': lowest_price.get('currency') if lowest_price else None,
                        'highest_price_amount': highest_price.get('amount') if highest_price else None,
                        'highest_price_currency': highest_price.get('currency') if highest_price else None,
                        'inventory': product_data.get('inventory'),
                        'product_sales': product_data.get('product_sales'),
                        'sample_quota': product_data.get('sample_quota'),
                        'total_commission_rate': product_data.get('total_commission_rate'),
                        'creator_commission_rate': product_data.get('creator_commission_rate'),
                        'partner_commission_rate': product_data.get('partner_commission_rate'),
                        'open_collaboration_commission_rate': product_data.get('open_collaboration_commission_rate'),
                        'sku_information_list': sanitized_sku_info,
                        'raw_data': sanitized_product_data,
                        'last_synced_at': timezone.now()
                    }
                    
                    # Use update_or_create to handle duplicates
                    product, created = CampaignProduct.objects.update_or_create(
                        product_id=product_id,
                        campaign_id=campaign_id,
                        defaults=product_fields
                    )
                    
                    if created:
                        saved_count += 1
                        logger.debug(f"✅ Created new product: {product_id}")
                    else:
                        updated_count += 1
                        logger.debug(f"🔄 Updated existing product: {product_id}")
                        
                except Exception as e:
                    error_msg = f"Failed to save product {product_data.get('id', 'UNKNOWN')}: {str(e)}"
                    logger.error(f"❌ {error_msg}")
                    errors.append(error_msg)
                    skipped_count += 1
        
        result = {
            "saved_count": saved_count,
            "updated_count": updated_count,
            "skipped_count": skipped_count,
            "errors": errors
        }
        
        logger.info(f"💾 Campaign {campaign_id} products save result: {result}")
        return result
    
    def fetch_and_save_all_campaign_products(self) -> Dict[str, Any]:
        """
        Fetch products for all campaigns in the database and save them.
        
        Returns:
            Dict with overall statistics
        """
        logger.info("🚀 Starting to fetch products for all campaigns")
        
        # Get all campaign IDs from database
        campaign_ids = list(Campaign.objects.values_list('campaign_id', flat=True))
        
        if not campaign_ids:
            logger.warning("⚠️ No campaigns found in database")
            return {
                "total_campaigns": 0,
                "successful_campaigns": 0,
                "failed_campaigns": 0,
                "total_products_saved": 0,
                "total_products_updated": 0,
                "errors": []
            }
        
        logger.info(f"📊 Found {len(campaign_ids)} campaigns to process")
        
        successful_campaigns = 0
        failed_campaigns = 0
        total_products_saved = 0
        total_products_updated = 0
        errors = []

        # Track campaigns that consistently fail (for potential blacklisting)
        first_page_failures = []
        timeout_campaigns = []
        
        for i, campaign_id in enumerate(campaign_ids, 1):
            try:
                logger.info(f"📦 Processing campaign {i}/{len(campaign_ids)}: {campaign_id}")

                # Check if this campaign is in the problematic campaigns list
                if campaign_id in self.PROBLEMATIC_CAMPAIGNS:
                    failure_count = self.PROBLEMATIC_CAMPAIGNS[campaign_id]
                    if failure_count >= 3:  # Skip campaigns that failed 3+ times
                        logger.warning(f"⚠️ Skipping campaign {campaign_id} - blacklisted due to {failure_count} consecutive first-page failures")
                        errors.append(f"Campaign {campaign_id}: Skipped (blacklisted after {failure_count} failures)")
                        failed_campaigns += 1
                        continue

                # Log circuit breaker status before API call
                cb_status = get_circuit_breaker_status()
                logger.info(f"🔧 Circuit breaker status: {cb_status['state']} (failures: {cb_status['failure_count']})")

                # If circuit breaker is open, skip remaining campaigns to avoid wasted attempts
                if cb_status['state'] == 'OPEN':
                    logger.warning(f"🚨 Circuit breaker is OPEN - skipping remaining {len(campaign_ids) - i + 1} campaigns")
                    remaining_campaigns = len(campaign_ids) - i + 1
                    failed_campaigns += remaining_campaigns
                    errors.append(f"Skipped {remaining_campaigns} campaigns due to circuit breaker protection")
                    break

                # Add progressive delay between campaigns to reduce API load
                if i > 1:  # Skip delay for first campaign
                    delay = min(2 + (failed_campaigns * 0.5), 10)  # 2s base + 0.5s per failure, max 10s
                    logger.info(f"⏱️ Waiting {delay:.1f}s before next campaign (API load management)")
                    time.sleep(delay)

                # Fetch products for this campaign using specialized retry mechanism
                products_data = retry_tiktok_campaign_products_call(
                    self.partner_api.get_campaign_products,
                    campaign_id=campaign_id
                )
                
                if products_data:
                    # Save products to database
                    save_result = self.save_products_from_api(campaign_id, products_data)
                    
                    total_products_saved += save_result['saved_count']
                    total_products_updated += save_result['updated_count']
                    
                    if save_result['errors']:
                        errors.extend(save_result['errors'])
                    
                    successful_campaigns += 1
                    logger.info(f"✅ Campaign {campaign_id}: {save_result['saved_count']} new, {save_result['updated_count']} updated")
                else:
                    logger.warning(f"⚠️ No products found for campaign {campaign_id}")
                    successful_campaigns += 1  # Still count as successful

            except CircuitBreakerError as cb_error:
                error_msg = f"Circuit breaker protection activated for campaign {campaign_id}: {str(cb_error)}"
                logger.error(f"🚨 {error_msg}")
                errors.append(error_msg)
                failed_campaigns += 1
                # Circuit breaker is open, might want to stop processing more campaigns
                logger.warning("⚠️ Circuit breaker is open - consider stopping batch processing")

            except Exception as e:
                # Provide more specific error information for 504 timeouts
                error_str = str(e)
                if "504" in error_str and "Gateway Time-out" in error_str:
                    # Track this as a timeout campaign for analysis
                    timeout_campaigns.append(campaign_id)

                    # Check if this looks like a first-page failure (no page_token in URL)
                    if "page_token=" not in error_str:
                        first_page_failures.append(campaign_id)

                        # Update blacklist counter for this campaign
                        if campaign_id in self.PROBLEMATIC_CAMPAIGNS:
                            self.PROBLEMATIC_CAMPAIGNS[campaign_id] += 1
                        else:
                            self.PROBLEMATIC_CAMPAIGNS[campaign_id] = 1

                        failure_count = self.PROBLEMATIC_CAMPAIGNS[campaign_id]
                        error_msg = f"Campaign {campaign_id}: First page timeout (504) - Campaign may be too large (failure #{failure_count})"
                        logger.error(f"🚫 {error_msg}")

                        if failure_count >= 3:
                            logger.warning(f"⚠️ Campaign {campaign_id} will be blacklisted after {failure_count} consecutive first-page failures")
                        else:
                            logger.info(f"💡 Campaign {campaign_id} failed on first page - tracking for potential blacklisting")
                    else:
                        error_msg = f"Campaign {campaign_id}: Pagination timeout (504) - Got partial results but later pages failed"
                        logger.error(f"⏱️ {error_msg}")

                elif "HTTP error" in error_str:
                    error_msg = f"Campaign {campaign_id}: TikTok API error - {error_str}"
                    logger.error(f"🌐 {error_msg}")
                else:
                    error_msg = f"Campaign {campaign_id}: Processing failed - {error_str}"
                    logger.error(f"❌ {error_msg}")

                errors.append(error_msg)
                failed_campaigns += 1
        
        result = {
            "total_campaigns": len(campaign_ids),
            "successful_campaigns": successful_campaigns,
            "failed_campaigns": failed_campaigns,
            "total_products_saved": total_products_saved,
            "total_products_updated": total_products_updated,
            "errors": errors,
            "failure_analysis": {
                "first_page_timeouts": len(first_page_failures),
                "total_timeouts": len(timeout_campaigns),
                "first_page_timeout_campaigns": first_page_failures[:5],  # Show first 5 for analysis
                "timeout_campaigns": timeout_campaigns[:5]  # Show first 5 for analysis
            }
        }

        # Log failure analysis
        if first_page_failures:
            logger.warning(f"🚫 {len(first_page_failures)} campaigns failed on first page (may need blacklisting): {first_page_failures[:3]}")
        if timeout_campaigns:
            logger.warning(f"⏱️ {len(timeout_campaigns)} campaigns had timeout issues: {timeout_campaigns[:3]}")

        logger.info(f"🎉 Completed processing all campaigns: {result}")
        return result
    
    def get_products_by_campaign(self, campaign_id: str) -> List[CampaignProduct]:
        """Get all products for a specific campaign"""
        return list(CampaignProduct.objects.filter(campaign_id=campaign_id))
    
    def get_products_by_status(self, review_status: str) -> List[CampaignProduct]:
        """Get all products with a specific review status"""
        return list(CampaignProduct.objects.filter(review_status=review_status))
    
    def get_available_products(self) -> List[CampaignProduct]:
        """Get all available products"""
        return list(CampaignProduct.objects.filter(is_available=True))
    
    def get_products_by_shop(self, shop_name: str) -> List[CampaignProduct]:
        """Get all products from a specific shop"""
        return list(CampaignProduct.objects.filter(shop_name=shop_name))
    
    def get_product_stats(self) -> Dict[str, Any]:
        """Get statistics about campaign products"""
        total_products = CampaignProduct.objects.count()
        approved_products = CampaignProduct.objects.filter(review_status='APPROVED').count()
        pending_products = CampaignProduct.objects.filter(review_status='PENDING').count()
        available_products = CampaignProduct.objects.filter(is_available=True).count()
        
        return {
            "total_products": total_products,
            "approved_products": approved_products,
            "pending_products": pending_products,
            "available_products": available_products,
            "unique_campaigns": CampaignProduct.objects.values('campaign_id').distinct().count(),
            "unique_shops": CampaignProduct.objects.values('shop_name').distinct().count()
        }
