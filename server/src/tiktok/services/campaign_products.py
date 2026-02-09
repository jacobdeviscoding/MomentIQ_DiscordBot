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

        # Known problematic campaigns (from recent sync results)
        "7493478275915876139": 1,  # First page timeout (504) - Campaign may be too large
        "7493419715589408555": 1,  # First page timeout (504) - Campaign may be too large
        "7491987604664436526": 1,  # First page timeout (504) - Campaign may be too large
        "7465403008244123435": 1,  # First page timeout (504) - Campaign may be too large

        # New problematic campaigns (from latest sync results)
        "7561167539876562701": 1,  # First page timeout (504) - Campaign may be too large
        "7510186412001675051": 1,  # First page timeout (504) - Campaign may be too large
        "7493484862259775278": 1,  # First page timeout (504) - Campaign may be too large
        "7493483991556146987": 1,  # First page timeout (504) - Campaign may be too large
        "7493483664815720234": 1,  # First page timeout (504) - Campaign may be too large
        "7569269399279699726": 1,  # Page 2 timeout (504) - Campaign may be too large (9000 products)
    }

    def __init__(self):
        self.partner_api = PartnerAPI()

    def _track_timeout_campaign(self, campaign_id: str, error_message: str):
        """
        Track a campaign that experienced a timeout error in the database.

        Args:
            campaign_id: Campaign ID that timed out
            error_message: Full error message from the timeout
        """
        try:
            from tiktok.models import TimeoutCampaign, Campaign
            from django.utils import timezone
            import re

            # Extract timeout details from error message
            timeout_type = 'FIRST_PAGE' if 'page_token=' not in error_message else 'PAGINATION'
            http_status_code = 504 if '504' in error_message else None

            # Try to extract page number and page size from error message
            page_number = None
            page_size = None

            # Look for page information in the error message
            page_match = re.search(r'page (\d+)', error_message, re.IGNORECASE)
            if page_match:
                page_number = int(page_match.group(1))

            size_match = re.search(r'page_size=(\d+)', error_message)
            if size_match:
                page_size = int(size_match.group(1))

            # Get campaign name if available
            campaign_name = None
            campaign_type = None
            try:
                campaign = Campaign.objects.filter(campaign_id=campaign_id).first()
                if campaign:
                    campaign_name = campaign.name
                    campaign_type = campaign.campaign_type
            except Exception:
                pass  # Campaign might not exist in database yet

            # Get or create timeout campaign record
            timeout_campaign, created = TimeoutCampaign.objects.get_or_create(
                campaign_id=campaign_id,
                defaults={
                    'campaign_name': campaign_name,
                    'timeout_type': timeout_type,
                    'page_number': page_number,
                    'page_size': page_size,
                    'error_message': error_message[:2000],  # Truncate if too long
                    'http_status_code': http_status_code,
                    'campaign_type': campaign_type,
                    'failure_count': 1,
                    'status': 'ACTIVE'
                }
            )

            if not created:
                # Update existing record
                timeout_campaign.increment_failure(
                    error_message=error_message[:2000],
                    timeout_type=timeout_type,
                    page_number=page_number,
                    page_size=page_size,
                    http_status_code=http_status_code
                )

            logger.info(f"📊 Tracked timeout for campaign {campaign_id} (failure #{timeout_campaign.failure_count})")

        except Exception as tracking_error:
            logger.error(f"❌ Failed to track timeout campaign {campaign_id}: {tracking_error}")
            # Don't let tracking errors break the main sync process

    def _mark_campaign_successful(self, campaign_id: str, product_count: int):
        """
        Mark a campaign as successfully synced in the timeout tracking system.

        Args:
            campaign_id: Campaign ID that was successfully synced
            product_count: Number of products successfully retrieved
        """
        try:
            from tiktok.models import TimeoutCampaign

            # Check if this campaign was previously tracked as problematic
            timeout_campaign = TimeoutCampaign.objects.filter(campaign_id=campaign_id).first()

            if timeout_campaign:
                # Mark as successful and update status
                timeout_campaign.mark_successful(product_count)
                logger.info(f"🎉 Campaign {campaign_id} marked as resolved (was problematic with {timeout_campaign.failure_count} failures)")

                # Also remove from in-memory problematic campaigns list
                if campaign_id in self.PROBLEMATIC_CAMPAIGNS:
                    del self.PROBLEMATIC_CAMPAIGNS[campaign_id]
                    logger.info(f"🧹 Removed campaign {campaign_id} from in-memory problematic list")

        except Exception as tracking_error:
            logger.error(f"❌ Failed to mark campaign {campaign_id} as successful: {tracking_error}")
            # Don't let tracking errors break the main sync process

    def _get_campaign_products_with_small_pages(self, campaign_id: str, initial_page_size: int = 50):
        """
        Get campaign products using consistent small page sizes to avoid timeouts.
        This is used for campaigns that have previously failed with normal page sizes.

        Args:
            campaign_id: Campaign ID to fetch products for
            initial_page_size: Consistent page size for all pages (default: 50)

        Returns:
            List of products
        """
        logger.info(f"🔍 Using small page strategy for campaign {campaign_id} (consistent page_size={initial_page_size})")

        # We'll call the integration method directly with custom parameters

        # Create a custom API call with small page size
        products = []
        next_page_token = None
        page_count = 0
        max_pages = 500  # Allow many more pages for large campaigns (50 products × 500 pages = 25,000 products max)

        partner_auth = self.partner_api.partner_auth_info
        if not partner_auth.access_token:
            raise Exception("Partner access token is missing")

        # Get category asset cipher from the partner service (not from partner_auth)
        from tiktok.services.partner import PartnerService
        partner_service = PartnerService()

        try:
            # Get all category assets and find the "Creator matchmaking" one
            category_assets = partner_service.get_category_assets(None)
            category_asset_cipher = None

            # Look for Creator matchmaking category by name (preferred method)
            for asset in category_assets:
                if hasattr(asset, 'category_name') and 'Creator matchmaking' in asset.category_name:
                    category_asset_cipher = asset.cipher
                    break

            # If not found by name, look for category_id 839312
            if not category_asset_cipher:
                for asset in category_assets:
                    if hasattr(asset, 'category_id') and str(asset.category_id) == '839312':
                        category_asset_cipher = asset.cipher
                        break

            # Fallback to first cipher if specific one not found
            if not category_asset_cipher and category_assets:
                category_asset_cipher = category_assets[0].cipher
                logger.warning("⚠️ Creator matchmaking cipher not found, using first available cipher")

            if not category_asset_cipher:
                raise Exception("No category asset ciphers found in database")

        except Exception as cipher_error:
            logger.error(f"❌ Error retrieving category asset cipher: {cipher_error}")
            raise Exception(f"Category asset cipher retrieval failed: {str(cipher_error)}")

        products_url = f"{self.partner_api.BASE_URL}affiliate_partner/202405/campaigns/{campaign_id}/products"

        while True:
            page_count += 1

            if page_count > max_pages:
                logger.warning(f"⚠️ Reached maximum page limit ({max_pages}) for small page strategy")
                break

            # Build parameters with consistent small page size
            additional_params = {
                "page_size": initial_page_size,  # Use consistent page size for all pages
                "category_asset_cipher": category_asset_cipher,
                "review_status": "APPROVED"  # Only fetch APPROVED products
            }

            if next_page_token and next_page_token != "0":
                additional_params["page_token"] = next_page_token

            # Make the API call using the same approach as the main get_campaign_products method
            try:
                # Generate signed URL
                signed_url = self.partner_api.get_signed_url(
                    base_url=products_url,
                    additional_params=additional_params,
                    shop=False,  # Partner APIs don't use shop ciphers
                )

                headers = {
                    "x-tts-access-token": partner_auth.access_token,
                    "Content-Type": "application/json",
                }

                # Make the request
                response = self.partner_api._make_request(
                    method="get",
                    url=signed_url,
                    headers=headers,
                    timeout=60  # Shorter timeout for small pages
                )
                response.raise_for_status()

                # Parse JSON response
                json_response = response.json()

                # Check for TikTok API error response
                api_code = json_response.get("code")
                api_message = json_response.get("message", "No message provided")

                if api_code is not None and api_code != 0:
                    logger.error(f"❌ TikTok API error - Code: {api_code}, Message: {api_message}")
                    raise Exception(f"TikTok API error (code {api_code}): {api_message}")

                response_data = json_response.get("data", {})
                page_products = response_data.get("products", [])

                if page_products:
                    products.extend(page_products)
                    logger.info(f"📄 Small page {page_count}: Retrieved {len(page_products)} products (total: {len(products)})")
                else:
                    logger.info(f"📄 Small page {page_count}: No products found")

                # Check for next page
                next_page_token = response_data.get('next_page_token')
                if not next_page_token or next_page_token == "0":
                    logger.info(f"✅ Small page strategy completed: {len(products)} total products from {page_count} pages")
                    break

            except Exception as page_error:
                logger.error(f"❌ Error on small page {page_count}: {str(page_error)}")
                # If we have some products already, return them; otherwise re-raise
                if products:
                    logger.warning(f"⚠️ Returning {len(products)} products from successful pages before error")
                    break
                else:
                    raise

        return products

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

    def _calculate_commission_rate(self, partner_rate: int, open_collab_rate: int, multiplier: float = 0.50) -> int:
        """
        Calculate commission rate using the formula:
        FLOOR(open_collab_rate + (partner_rate - open_collab_rate) * multiplier)

        Args:
            partner_rate: Partner commission rate as integer (e.g., 2000 = 20.00%)
            open_collab_rate: Open collaboration commission rate as integer (e.g., 1500 = 15.00%)
            multiplier: The multiplier constant (default: 0.50) - 50% split to creator

        Returns:
            Calculated commission rate as integer (e.g., 1700 = 17.00%)

        Example:
            partner_rate = 2000 (20%), open_collab_rate = 1500 (15%)
            Result: 15 + (20-15)*0.50 = 17.5 → floor to 17 → return 1700
            MomentIQ gets: 20 - 17 = 3%
        """
        import math

        if not partner_rate or not open_collab_rate:
            return None

        # Convert to percentage values
        open_rate = open_collab_rate / 100  # 15.00
        partner_rate_pct = partner_rate / 100  # 20.00

        # If open collaboration rate is bigger than or equal to partner rate, use partner rate
        if open_rate >= partner_rate_pct:
            return partner_rate

        # Apply the formula: open + (partner - open) * multiplier
        calculated_rate = open_rate + (partner_rate_pct - open_rate) * multiplier

        # Round DOWN (floor) and convert back to integer format - MomentIQ gets the rounded up portion
        rounded_rate = math.floor(calculated_rate)
        return int(rounded_rate * 100)  # Convert back to integer format (17 → 1700)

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

                    # Calculate the custom commission rate using the formula (50% split, floor rounding)
                    calculated_rate = self._calculate_commission_rate(
                        partner_rate=product_data.get('partner_commission_rate'),
                        open_collab_rate=product_data.get('open_collaboration_commission_rate'),
                        multiplier=0.50
                    )
                    if calculated_rate is not None:
                        product_fields['calculated_commission_rate'] = calculated_rate

                    # Use update_or_create to handle duplicates
                    product, created = CampaignProduct.objects.update_or_create(
                        product_id=product_id,
                        campaign_id=campaign_id,
                        defaults=product_fields
                    )
                    
                    if created:
                        saved_count += 1
                        # logger.debug(f"✅ Created new product: {product_id}")
                    else:
                        updated_count += 1
                        # logger.debug(f"🔄 Updated existing product: {product_id}")
                        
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

        # Update product count for the campaign after saving products
        if saved_count > 0 or updated_count > 0:
            try:
                campaign = Campaign.objects.get(campaign_id=campaign_id)
                new_count = campaign.update_product_count()
                logger.info(f"🔢 Updated product count for campaign {campaign_id}: {new_count} products")
                result["product_count_updated"] = new_count
            except Campaign.DoesNotExist:
                logger.warning(f"⚠️ Campaign {campaign_id} not found in database, skipping product count update")
                result["product_count_updated"] = None
            except Exception as e:
                logger.error(f"❌ Failed to update product count for campaign {campaign_id}: {e}")
                result["product_count_updated"] = None

        logger.info(f"💾 Campaign {campaign_id} products save result: {result}")
        return result

    def _sort_campaigns_by_success_likelihood(self, campaign_ids: List[str]) -> List[str]:
        """
        Sort campaigns to process likely-successful ones first.
        This helps build up successful API calls before hitting problematic ones.

        Args:
            campaign_ids: List of campaign IDs to sort

        Returns:
            Sorted list of campaign IDs
        """
        # Separate campaigns into categories
        never_failed = []
        failed_once = []
        failed_twice = []
        blacklisted = []

        for campaign_id in campaign_ids:
            failure_count = self.PROBLEMATIC_CAMPAIGNS.get(campaign_id, 0)
            if failure_count == 0:
                never_failed.append(campaign_id)
            elif failure_count == 1:
                failed_once.append(campaign_id)
            elif failure_count == 2:
                failed_twice.append(campaign_id)
            else:
                blacklisted.append(campaign_id)

        # Sort within each category (newest campaigns first - they might be smaller)
        never_failed.sort(reverse=True)
        failed_once.sort(reverse=True)
        failed_twice.sort(reverse=True)
        blacklisted.sort(reverse=True)

        # Combine in order of success likelihood
        sorted_campaigns = never_failed + failed_once + failed_twice + blacklisted

        logger.info(f"📊 Campaign sorting: {len(never_failed)} never failed, {len(failed_once)} failed once, {len(failed_twice)} failed twice, {len(blacklisted)} blacklisted")

        return sorted_campaigns

    def fetch_and_save_all_campaign_products(self) -> Dict[str, Any]:
        """
        Fetch products for all campaigns in the database and save them.
        
        Returns:
            Dict with overall statistics
        """
        logger.info("🚀 Starting to fetch products for all campaigns")
        
        # Get all campaign IDs from database, excluding CLOSED campaigns
        campaign_ids = list(Campaign.objects.exclude(status='CLOSED').values_list('campaign_id', flat=True))

        # Log filtering results
        total_campaigns = Campaign.objects.count()
        closed_campaigns = Campaign.objects.filter(status='CLOSED').count()
        active_campaigns = len(campaign_ids)

        logger.info(f"📊 Campaign filtering results:")
        logger.info(f"   • Total campaigns in database: {total_campaigns}")
        logger.info(f"   • CLOSED campaigns excluded: {closed_campaigns}")
        logger.info(f"   • Active campaigns to process: {active_campaigns}")
        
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
        
        # Sort campaigns by success likelihood to process easier ones first
        campaign_ids = self._sort_campaigns_by_success_likelihood(campaign_ids)

        logger.info(f"📊 Found {len(campaign_ids)} campaigns to process (sorted by success likelihood)")
        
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
                    elif failure_count >= 1:  # Use small pages for campaigns that failed before
                        logger.info(f"🔄 Using small page sizes for campaign {campaign_id} (previous failures: {failure_count})")
                        try:
                            # Use even smaller page size for campaigns with multiple failures
                            small_page_size = 30 if failure_count >= 2 else 50
                            products = self._get_campaign_products_with_small_pages(campaign_id, initial_page_size=small_page_size)
                            if products:
                                logger.info(f"✅ Successfully retrieved {len(products)} products using small pages for campaign {campaign_id}")
                                save_result = self.save_products_from_api(campaign_id, products)
                                total_products_saved += save_result.get('saved_count', 0)
                                total_products_updated += save_result.get('updated_count', 0)

                                # Handle any errors from saving
                                if save_result.get('errors'):
                                    errors.extend(save_result['errors'])

                                successful_campaigns += 1
                                logger.info(f"✅ Campaign {campaign_id} (small pages): {save_result.get('saved_count', 0)} new, {save_result.get('updated_count', 0)} updated")

                                # Reset failure count on success
                                if campaign_id in self.PROBLEMATIC_CAMPAIGNS:
                                    del self.PROBLEMATIC_CAMPAIGNS[campaign_id]
                                    logger.info(f"🎉 Campaign {campaign_id} recovered - removed from problematic list")
                                continue
                            else:
                                logger.warning(f"⚠️ No products found for campaign {campaign_id} even with small pages")
                                errors.append(f"Campaign {campaign_id}: No products found (small pages)")
                                failed_campaigns += 1
                                continue
                        except Exception as small_page_error:
                            logger.error(f"🚫 Small page approach also failed for campaign {campaign_id}: {small_page_error}")
                            # Continue with normal processing to increment failure count
                            pass

                # Log circuit breaker status before API call
                cb_status = get_circuit_breaker_status()
                logger.info(f"🔧 Circuit breaker status: {cb_status['state']} (failures: {cb_status['failure_count']})")

                # If circuit breaker is open, try to reset it if we've had some successes
                if cb_status['state'] == 'OPEN':
                    if successful_campaigns >= 10:  # If we've had some successes, try to reset
                        logger.info(f"🔄 Circuit breaker is OPEN but we've had {successful_campaigns} successes - attempting reset")
                        from utils.api_retry import reset_circuit_breaker
                        reset_circuit_breaker()
                        logger.info("✅ Circuit breaker reset attempted")
                    else:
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

                # Check if this campaign has failed before and use adaptive strategy
                failure_count = self.PROBLEMATIC_CAMPAIGNS.get(campaign_id, 0)

                if failure_count > 0:
                    logger.info(f"🔄 Campaign {campaign_id} has {failure_count} previous failures - using adaptive retry strategy")

                    # For campaigns with previous failures, try with smaller page size first
                    try:
                        # Use progressively smaller page sizes based on failure count
                        small_page_size = max(15, 30 - (failure_count * 5))  # 30, 25, 20, 15
                        logger.info(f"🔄 Using adaptive small page size: {small_page_size} (based on {failure_count} failures)")
                        products_data = retry_tiktok_campaign_products_call(
                            self._get_campaign_products_with_small_pages,
                            campaign_id=campaign_id,
                            initial_page_size=small_page_size
                        )
                    except Exception as small_page_error:
                        logger.warning(f"⚠️ Small page strategy failed for campaign {campaign_id}: {small_page_error}")
                        # Fall back to normal strategy
                        products_data = retry_tiktok_campaign_products_call(
                            self.partner_api.get_campaign_products,
                            campaign_id=campaign_id
                        )
                else:
                    # Normal strategy for campaigns without previous failures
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

                    # Mark campaign as successfully synced in timeout tracking
                    self._mark_campaign_successful(campaign_id, len(products_data))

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

                    # Save timeout campaign to database for persistent tracking
                    self._track_timeout_campaign(campaign_id, error_str)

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

        # Auto-suggest blacklist updates for new failing campaigns
        if first_page_failures:
            new_failures = [cid for cid in first_page_failures if cid not in self.PROBLEMATIC_CAMPAIGNS]
            if new_failures:
                logger.warning(f"💡 SUGGESTION: Add these new failing campaigns to PROBLEMATIC_CAMPAIGNS blacklist:")
                for campaign_id in new_failures[:5]:  # Show first 5
                    logger.warning(f"   \"{campaign_id}\": 1,  # First page timeout (504) - Campaign may be too large")

        logger.info(f"🎉 Completed processing all campaigns: {result}")
        return result

    def fetch_and_save_products_for_campaign(self, campaign_id: str, **api_params) -> Dict[str, Any]:
        """
        Fetch and save products for a single campaign using the same logic as
        sync_single_campaign_products API (handles all pages and problematic campaigns).

        Args:
            campaign_id: The campaign ID to fetch products for
            **api_params: API parameters like query_type_filter, status, etc. (for logging only)

        Returns:
            Dict with success status, products_saved, products_updated, and error info
        """
        import time

        try:
            logger.info(f"🎯 Fetching ALL pages of products for campaign {campaign_id}")
            logger.info(f"📋 Campaign filtering was done with params: {api_params} (these don't affect product fetching)")

            start_time = time.time()

            # Initialize variables
            is_partial_result = False
            timeout_reason = None
            total_pages = "N/A"

            # Check if this campaign is in the problematic campaigns list
            if campaign_id in self.PROBLEMATIC_CAMPAIGNS:
                failure_count = self.PROBLEMATIC_CAMPAIGNS[campaign_id]
                logger.info(f"🔄 Campaign {campaign_id} is in problematic list (failures: {failure_count}) - using small page strategy")
                products_data = self._get_campaign_products_with_small_pages(campaign_id, initial_page_size=50)
            else:
                # Use the method that fetches ALL pages and returns request_id
                result = self.partner_api.get_campaign_products_with_request_id(
                    campaign_id=campaign_id
                )
                products_data = result["products"]
                total_pages = result["total_pages"]
                is_partial_result = result.get("partial_result", False)
                timeout_reason = result.get("timeout_reason", None)

            processing_time = time.time() - start_time

            if products_data:
                # Save products to database
                save_result = self.save_products_from_api(campaign_id, products_data)

                logger.info(f"✅ Campaign {campaign_id}: {save_result['saved_count']} new, {save_result['updated_count']} updated (pages: {total_pages}, time: {processing_time:.2f}s)")

                return {
                    "success": True,
                    "products_saved": save_result['saved_count'],
                    "products_updated": save_result['updated_count'],
                    "total_products": len(products_data),
                    "total_pages": total_pages,
                    "processing_time": round(processing_time, 2),
                    "partial_result": is_partial_result,
                    "timeout_reason": timeout_reason,
                    "errors": save_result.get('errors', [])
                }
            else:
                logger.warning(f"⚠️ No products found for campaign {campaign_id}")
                return {
                    "success": True,  # Still count as successful
                    "products_saved": 0,
                    "products_updated": 0,
                    "total_products": 0,
                    "total_pages": total_pages,
                    "processing_time": round(processing_time, 2),
                    "errors": []
                }

        except Exception as e:
            error_msg = f"Failed to fetch products for campaign {campaign_id}: {str(e)}"
            logger.error(f"❌ {error_msg}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return {
                "success": False,
                "products_saved": 0,
                "products_updated": 0,
                "total_products": 0,
                "error": error_msg,
                "errors": [error_msg]
            }

    def fetch_and_save_campaign_products_by_type(self, campaign_type: str, query_type_filters: List[str], status_filters: List[str]) -> Dict[str, Any]:
        """
        Fetch products for campaigns of a specific type with specific filtering rules.

        Args:
            campaign_type: Type of campaigns to process (EXCLUSIVE_TIKTOK_SHOP, SELLER_CAMPAIGNS, GS_SELLING_CAMPAIGNS, or OTHER)
            query_type_filters: List of query_type_filter values to use
            status_filters: List of status values to include

        Returns:
            Dict with statistics for this campaign type
        """
        logger.info(f"🚀 Starting to fetch products for {campaign_type} campaigns")

        # Get campaigns based on type
        if campaign_type == "OTHER":
            # Get campaigns that don't match the 4 main types (including MY_CAMPAIGNS)
            campaign_queryset = Campaign.objects.exclude(
                campaign_type__in=["EXCLUSIVE_TIKTOK_SHOP", "SELLER_CAMPAIGNS", "GS_SELLING_CAMPAIGNS", "MY_CAMPAIGNS"]
            ).filter(status__in=status_filters)
            logger.info(f"📊 Processing OTHER campaign types (excluding EXCLUSIVE_TIKTOK_SHOP, SELLER_CAMPAIGNS, GS_SELLING_CAMPAIGNS, MY_CAMPAIGNS)")
        else:
            # Get campaigns of specific type
            campaign_queryset = Campaign.objects.filter(
                campaign_type=campaign_type,
                status__in=status_filters
            )
            logger.info(f"📊 Processing {campaign_type} campaigns with status in {status_filters}")

        # Get campaign IDs and types
        campaigns_data = list(campaign_queryset.values('campaign_id', 'campaign_type'))
        campaign_ids = [c['campaign_id'] for c in campaigns_data]
        campaign_types_processed = list(set(c['campaign_type'] for c in campaigns_data))

        # Log filtering results
        total_campaigns_in_db = Campaign.objects.count()
        filtered_campaigns = len(campaign_ids)

        logger.info(f"📊 Campaign filtering results:")
        logger.info(f"   • Total campaigns in database: {total_campaigns_in_db}")
        logger.info(f"   • {campaign_type} campaigns to process: {filtered_campaigns}")
        logger.info(f"   • Campaign types found: {campaign_types_processed}")
        logger.info(f"   • Query type filters: {query_type_filters}")
        logger.info(f"   • Status filters: {status_filters}")

        if not campaign_ids:
            logger.warning(f"📭 No {campaign_type} campaigns found with the specified filters")
            return {
                "total_campaigns": 0,
                "successful_campaigns": 0,
                "failed_campaigns": 0,
                "total_products_saved": 0,
                "total_products_updated": 0,
                "campaign_types_processed": [],
                "errors": []
            }

        # Process campaigns with type-specific rules
        successful_campaigns = 0
        failed_campaigns = 0
        total_products_saved = 0
        total_products_updated = 0
        errors = []

        for i, campaign_id in enumerate(campaign_ids, 1):
            try:
                logger.info(f"🔄 Processing campaign {i}/{len(campaign_ids)}: {campaign_id}")

                # Log circuit breaker status before API call
                from utils.api_retry import get_circuit_breaker_status, reset_circuit_breaker
                cb_status = get_circuit_breaker_status()
                logger.info(f"🔧 Circuit breaker status: {cb_status['state']} (failures: {cb_status['failure_count']})")

                # If circuit breaker is open, try to reset it if we've had some successes
                if cb_status['state'] == 'OPEN':
                    if successful_campaigns >= 3:  # Lower threshold for faster recovery
                        logger.info(f"🔄 Circuit breaker is OPEN but we've had {successful_campaigns} successes - attempting reset")
                        reset_circuit_breaker()
                        logger.info("✅ Circuit breaker reset attempted")
                        # Re-check status after reset
                        cb_status = get_circuit_breaker_status()
                        logger.info(f"🔧 Circuit breaker status after reset: {cb_status['state']}")
                    else:
                        logger.warning(f"🚨 Circuit breaker is OPEN - skipping remaining {len(campaign_ids) - i + 1} campaigns")
                        remaining_campaigns = len(campaign_ids) - i + 1
                        failed_campaigns += remaining_campaigns
                        errors.append(f"Skipped {remaining_campaigns} campaigns due to circuit breaker protection")
                        break

                # Add progressive delay between campaigns to reduce API load
                if i > 1:  # Skip delay for first campaign
                    delay = min(0.5 + (failed_campaigns * 0.2), 3)  # Reduced delays: 0.5s base + 0.2s per failure, max 3s
                    logger.info(f"⏱️ Waiting {delay:.1f}s before next campaign (API load management)")
                    time.sleep(delay)

                # Determine query_type_filter and status for this campaign type
                # For now, use the first filter in the list (can be enhanced later)
                query_type_filter = query_type_filters[0] if query_type_filters else "DEFAULT"

                # Use the TikTok API rules for this campaign type (matching sync_all_campaigns)
                if campaign_type == "EXCLUSIVE_TIKTOK_SHOP":
                    # EXCLUSIVE_TIKTOK_SHOP: JOINED + UNSPECIFIED
                    api_params = {
                        "query_type_filter": "JOINED",
                        "status": "UNSPECIFIED"
                    }
                elif campaign_type == "MY_CAMPAIGNS":
                    # MY_CAMPAIGNS: DEFAULT + ONGOING
                    api_params = {
                        "query_type_filter": "DEFAULT",
                        "status": "ONGOING"
                    }
                elif campaign_type == "SELLER_CAMPAIGNS":
                    # SELLER_CAMPAIGNS: JOINED + ONGOING
                    api_params = {
                        "query_type_filter": "JOINED",
                        "status": "ONGOING"
                    }
                elif campaign_type == "GS_SELLING_CAMPAIGNS":
                    # GS_SELLING_CAMPAIGNS: DEFAULT + ONGOING
                    api_params = {
                        "query_type_filter": "DEFAULT",
                        "status": "ONGOING"
                    }
                elif campaign_type == "OTHER":
                    # Use provided filters for truly other types
                    api_params = {
                        "query_type_filter": query_type_filter,
                        "status": status_filters[0] if status_filters else "READY"
                    }
                else:
                    # Default parameters
                    api_params = {
                        "query_type_filter": "DEFAULT",
                        "status": "READY"
                    }

                logger.info(f"🎯 Using API parameters for {campaign_type}: {api_params}")

                # Fetch and save products for this campaign
                result = self.fetch_and_save_products_for_campaign(campaign_id, **api_params)

                if result["success"]:
                    successful_campaigns += 1
                    total_products_saved += result.get("products_saved", 0)
                    total_products_updated += result.get("products_updated", 0)
                    logger.info(f"✅ Campaign {campaign_id}: {result.get('products_saved', 0)} saved, {result.get('products_updated', 0)} updated")
                else:
                    failed_campaigns += 1
                    error_msg = result.get('error', 'Unknown error')

                    # Check if this is a circuit breaker error
                    if "Circuit breaker is OPEN" in error_msg:
                        logger.error(f"🚨 Circuit breaker opened during API call for campaign {campaign_id}")
                        errors.append(f"Campaign {campaign_id}: {error_msg}")

                        # Stop processing remaining campaigns when circuit breaker opens
                        logger.warning("⚠️ Circuit breaker opened during processing - stopping batch")
                        remaining_campaigns = len(campaign_ids) - i
                        if remaining_campaigns > 0:
                            failed_campaigns += remaining_campaigns
                            errors.append(f"Skipped {remaining_campaigns} remaining campaigns due to circuit breaker protection")
                        break
                    else:
                        errors.append(f"Campaign {campaign_id}: {error_msg}")
                        logger.error(f"❌ Campaign {campaign_id}: {error_msg}")

            except Exception as e:
                from utils.api_retry import CircuitBreakerError

                if isinstance(e, CircuitBreakerError):
                    error_msg = f"Circuit breaker protection activated for campaign {campaign_id}: {str(e)}"
                    logger.error(f"🚨 {error_msg}")
                    errors.append(error_msg)
                    failed_campaigns += 1
                    # Circuit breaker is open, stop processing more campaigns
                    logger.warning("⚠️ Circuit breaker is open - stopping batch processing")
                    remaining_campaigns = len(campaign_ids) - i
                    failed_campaigns += remaining_campaigns
                    errors.append(f"Skipped {remaining_campaigns} remaining campaigns due to circuit breaker protection")
                    break
                else:
                    failed_campaigns += 1
                    error_msg = f"Campaign {campaign_id}: Exception - {str(e)}"
                    errors.append(error_msg)
                    logger.error(f"💥 {error_msg}")

        result = {
            "total_campaigns": len(campaign_ids),
            "successful_campaigns": successful_campaigns,
            "failed_campaigns": failed_campaigns,
            "total_products_saved": total_products_saved,
            "total_products_updated": total_products_updated,
            "campaign_types_processed": campaign_types_processed,
            "errors": errors
        }

        logger.info(f"🎉 Completed processing {campaign_type} campaigns: {result}")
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

    def cleanup_duplicate_products(self, dry_run: bool = True, limit: Optional[int] = None) -> Dict[str, Any]:
        """
        Clean up duplicate campaign products with the same product_id.

        Logic:
        1. Group products by product_id
        2. For each group with duplicates:
           - Keep the record with highest commission rate (calculated_commission_rate or total_commission_rate)
           - If commission rates are equal, keep the most recent record (by last_synced_at)
           - Remove all other duplicate records

        Args:
            dry_run: If True, only show what would be deleted without deleting
            limit: Maximum number of product groups to process

        Returns:
            Dict with cleanup results and statistics
        """
        from django.db.models import Count
        from collections import defaultdict

        logger.info(f"🧹 Starting campaign products cleanup (dry_run={dry_run}, limit={limit})")
        start_time = timezone.now()

        # Find product_ids that have duplicates
        duplicate_product_ids = (
            CampaignProduct.objects
            .values('product_id')
            .annotate(count=Count('id'))
            .filter(count__gt=1)
            .values_list('product_id', flat=True)
        )

        if limit:
            duplicate_product_ids = duplicate_product_ids[:limit]

        duplicate_product_ids = list(duplicate_product_ids)
        total_product_groups = CampaignProduct.objects.values('product_id').distinct().count()
        duplicate_groups_found = len(duplicate_product_ids)

        logger.info(f"📊 Found {duplicate_groups_found} product groups with duplicates out of {total_product_groups} total groups")

        if duplicate_groups_found == 0:
            return {
                "total_product_groups": total_product_groups,
                "duplicate_groups_found": 0,
                "records_deleted": 0,
                "records_kept": 0,
                "dry_run": dry_run,
                "cleanup_summary": [],
                "message": "No duplicate products found"
            }

        cleanup_summary = []
        total_deleted = 0
        total_kept = 0

        with transaction.atomic():
            for product_id in duplicate_product_ids:
                # Get all records for this product_id
                products = list(
                    CampaignProduct.objects
                    .filter(product_id=product_id)
                    .order_by('-last_synced_at', '-calculated_commission_rate', '-total_commission_rate')
                )

                if len(products) <= 1:
                    continue  # Skip if no duplicates (shouldn't happen but safety check)

                # logger.info(f"🔍 Processing product_id {product_id}: {len(products)} records found")

                # Sort by commission rate (calculated first, then total as fallback), then by sync time
                products.sort(key=lambda p: (
                    p.calculated_commission_rate or p.total_commission_rate or 0,
                    p.last_synced_at
                ), reverse=True)

                # Keep the highest commission rate record (first after sorting)
                kept_records = [products[0]]
                deleted_records = products[1:]  # All others marked for deletion

                # Log what we're keeping and deleting
                best_product = products[0]
                best_commission = (best_product.calculated_commission_rate or best_product.total_commission_rate or 0) / 100
                logger.info(f"✅ Keeping product ID {best_product.id}: "
                          f"Campaign {best_product.campaign_id}, Commission {best_commission:.2f}%, "
                          f"Synced {best_product.last_synced_at}")

                # Log what we're deleting
                for product in deleted_records:
                    commission = (product.calculated_commission_rate or product.total_commission_rate or 0) / 100
                    logger.info(f"🗑️ {'[DRY RUN] Would delete' if dry_run else 'Deleting'} product ID {product.id}: "
                              f"Campaign {product.campaign_id}, Commission {commission:.2f}%, "
                              f"Synced {product.last_synced_at}")

                # Actually delete records if not dry run
                if not dry_run and deleted_records:
                    deleted_ids = [p.id for p in deleted_records]
                    CampaignProduct.objects.filter(id__in=deleted_ids).delete()

                # Create summary for this product
                product_summary = {
                    "product_id": product_id,
                    "total_records": len(products),
                    "kept": len(kept_records),
                    "deleted": len(deleted_records),
                    "kept_records": [
                        {
                            "id": p.id,
                            "campaign_id": p.campaign_id,
                            "commission_rate": f"{(p.calculated_commission_rate or p.total_commission_rate or 0)/100:.2f}%",
                            "last_synced": p.last_synced_at.isoformat()
                        }
                        for p in kept_records
                    ],
                    "deleted_records": [
                        {
                            "id": p.id,
                            "campaign_id": p.campaign_id,
                            "commission_rate": f"{(p.calculated_commission_rate or p.total_commission_rate or 0)/100:.2f}%",
                            "last_synced": p.last_synced_at.isoformat()
                        }
                        for p in deleted_records
                    ]
                }

                cleanup_summary.append(product_summary)
                total_kept += len(kept_records)
                total_deleted += len(deleted_records)

        end_time = timezone.now()
        duration = end_time - start_time

        logger.info(f"✅ Cleanup completed in {duration.total_seconds():.2f}s: "
                   f"{total_deleted} deleted, {total_kept} kept (dry_run={dry_run})")

        return {
            "total_product_groups": total_product_groups,
            "duplicate_groups_found": duplicate_groups_found,
            "records_deleted": total_deleted,
            "records_kept": total_kept,
            "dry_run": dry_run,
            "cleanup_summary": cleanup_summary,
            "processing_time": f"{duration.total_seconds():.2f}s"
        }

    def cleanup_closed_campaign_products(self, dry_run: bool = True) -> Dict[str, Any]:
        """
        Clean up campaign products from CLOSED campaigns.

        Since CLOSED campaigns are no longer active, their products should be removed
        to keep the database clean and avoid processing ended campaigns.

        Args:
            dry_run: If True, only show what would be deleted without actually deleting

        Returns:
            Dict with cleanup results and statistics
        """
        logger.info(f"🧹 Starting cleanup of products from CLOSED campaigns (dry_run={dry_run})")
        start_time = timezone.now()

        # Get all CLOSED campaign IDs
        closed_campaign_ids = list(Campaign.objects.filter(status='CLOSED').values_list('campaign_id', flat=True))

        if not closed_campaign_ids:
            logger.info("✅ No CLOSED campaigns found - nothing to clean up")
            return {
                "closed_campaigns_found": 0,
                "products_deleted": 0,
                "dry_run": dry_run,
                "message": "No CLOSED campaigns found"
            }

        logger.info(f"🔍 Found {len(closed_campaign_ids)} CLOSED campaigns")

        # Find products from CLOSED campaigns
        products_to_delete = CampaignProduct.objects.filter(campaign_id__in=closed_campaign_ids)
        products_count = products_to_delete.count()

        if products_count == 0:
            logger.info("✅ No products found from CLOSED campaigns - nothing to clean up")
            return {
                "closed_campaigns_found": len(closed_campaign_ids),
                "products_deleted": 0,
                "dry_run": dry_run,
                "message": f"Found {len(closed_campaign_ids)} CLOSED campaigns but no products to delete"
            }

        # Get some sample data for logging
        sample_products = list(products_to_delete.values('campaign_id', 'product_id', 'name')[:5])

        logger.info(f"🗑️ Found {products_count} products from CLOSED campaigns to delete")
        logger.info(f"📋 Sample products to delete: {sample_products}")

        deleted_count = 0
        if not dry_run:
            # Actually delete the products
            with transaction.atomic():
                deleted_count = products_to_delete.delete()[0]  # delete() returns (count, {model: count})
                logger.info(f"✅ Deleted {deleted_count} products from CLOSED campaigns")
        else:
            deleted_count = products_count
            logger.info(f"🔍 DRY RUN: Would delete {deleted_count} products from CLOSED campaigns")

        end_time = timezone.now()
        duration = end_time - start_time

        logger.info(f"✅ CLOSED campaign products cleanup completed in {duration.total_seconds():.2f}s: "
                   f"{deleted_count} products processed (dry_run={dry_run})")

        return {
            "closed_campaigns_found": len(closed_campaign_ids),
            "products_deleted": deleted_count,
            "dry_run": dry_run,
            "processing_time": f"{duration.total_seconds():.2f}s",
            "closed_campaign_ids": closed_campaign_ids[:10],  # Show first 10 for reference
            "message": f"{'Would delete' if dry_run else 'Deleted'} {deleted_count} products from {len(closed_campaign_ids)} CLOSED campaigns"
        }

    def cleanup_closed_campaigns(self, dry_run: bool = True) -> Dict[str, Any]:
        """
        Clean up CLOSED campaigns from the campaigns table.

        Since CLOSED campaigns are no longer active, they can be removed
        to keep the database clean and reduce storage overhead.

        Args:
            dry_run: If True, only show what would be deleted without actually deleting

        Returns:
            Dict with cleanup results and statistics
        """
        logger.info(f"🧹 Starting cleanup of CLOSED campaigns (dry_run={dry_run})")
        start_time = timezone.now()

        # Get all CLOSED campaigns
        closed_campaigns = Campaign.objects.filter(status='CLOSED')
        campaigns_count = closed_campaigns.count()

        if campaigns_count == 0:
            logger.info("✅ No CLOSED campaigns found - nothing to clean up")
            return {
                "campaigns_deleted": 0,
                "dry_run": dry_run,
                "message": "No CLOSED campaigns found"
            }

        # Get some sample data for logging
        sample_campaigns = list(closed_campaigns.values('campaign_id', 'name', 'campaign_end_time')[:5])

        logger.info(f"🗑️ Found {campaigns_count} CLOSED campaigns to delete")
        logger.info(f"📋 Sample campaigns to delete: {sample_campaigns}")

        deleted_count = 0
        if not dry_run:
            # Actually delete the campaigns
            with transaction.atomic():
                deleted_count = closed_campaigns.delete()[0]  # delete() returns (count, {model: count})
                logger.info(f"✅ Deleted {deleted_count} CLOSED campaigns")
        else:
            deleted_count = campaigns_count
            logger.info(f"🔍 DRY RUN: Would delete {deleted_count} CLOSED campaigns")

        end_time = timezone.now()
        duration = end_time - start_time

        logger.info(f"✅ CLOSED campaigns cleanup completed in {duration.total_seconds():.2f}s: "
                   f"{deleted_count} campaigns processed (dry_run={dry_run})")

        return {
            "campaigns_deleted": deleted_count,
            "dry_run": dry_run,
            "processing_time": f"{duration.total_seconds():.2f}s",
            "sample_campaigns": sample_campaigns,
            "message": f"{'Would delete' if dry_run else 'Deleted'} {deleted_count} CLOSED campaigns"
        }

    def cleanup_non_approved_products(self, dry_run: bool = True) -> Dict[str, Any]:
        """
        Remove all campaign products that are not APPROVED.

        This removes products with review_status: PENDING, REJECTED, PENDING_CLOSED, CLOSED, etc.
        Only keeps products with review_status: APPROVED.

        Args:
            dry_run: If True, only show what would be deleted without deleting

        Returns:
            Dict with cleanup results and statistics
        """
        from django.db import transaction

        logger.info(f"🧹 Starting cleanup of non-APPROVED campaign products (dry_run={dry_run})")
        start_time = timezone.now()

        # Get all products that are NOT approved
        non_approved_products = CampaignProduct.objects.exclude(review_status='APPROVED')

        # Get statistics by review_status
        from django.db.models import Count
        status_counts = (
            non_approved_products
            .values('review_status')
            .annotate(count=Count('id'))
            .order_by('-count')
        )

        total_non_approved = non_approved_products.count()
        total_approved = CampaignProduct.objects.filter(review_status='APPROVED').count()
        total_products = CampaignProduct.objects.count()

        logger.info(f"📊 Found {total_non_approved} non-APPROVED products out of {total_products} total products")
        logger.info(f"📊 APPROVED products: {total_approved}")

        # Log breakdown by status
        status_breakdown = []
        for status_info in status_counts:
            status = status_info['review_status']
            count = status_info['count']
            status_breakdown.append({"status": status, "count": count})
            logger.info(f"   - {status}: {count} products")

        if total_non_approved == 0:
            return {
                "total_products": total_products,
                "approved_products": total_approved,
                "non_approved_products": 0,
                "products_deleted": 0,
                "status_breakdown": [],
                "dry_run": dry_run,
                "processing_time_seconds": 0,
                "message": "No non-APPROVED products found. All products are already APPROVED."
            }

        # Get some sample data for logging
        sample_products = list(
            non_approved_products.values('campaign_id', 'product_id', 'name', 'review_status')[:5]
        )

        logger.info(f"📋 Sample non-APPROVED products to delete: {sample_products}")

        deleted_count = 0
        if not dry_run:
            # Actually delete the non-approved products
            with transaction.atomic():
                # First, handle foreign key constraints by deleting referencing records
                from tiktok.models import SampleProductMatch

                # Get product_ids that will be deleted
                product_ids_to_delete = list(non_approved_products.values_list('product_id', flat=True))

                # Delete referencing sample product matches
                referencing_matches = SampleProductMatch.objects.filter(product_id__in=product_ids_to_delete)
                referencing_matches_count = referencing_matches.count()

                if referencing_matches_count > 0:
                    logger.info(f"🔗 Deleting {referencing_matches_count} referencing sample product matches first")
                    referencing_matches.delete()

                # Now delete the non-approved products
                deleted_count = non_approved_products.delete()[0]  # delete() returns (count, {model: count})
                logger.info(f"✅ Deleted {deleted_count} non-APPROVED products")
        else:
            deleted_count = total_non_approved
            logger.info(f"🔍 DRY RUN: Would delete {deleted_count} non-APPROVED products")

        end_time = timezone.now()
        duration = end_time - start_time

        return {
            "total_products": total_products,
            "approved_products": total_approved,
            "non_approved_products": total_non_approved,
            "products_deleted": deleted_count,
            "status_breakdown": status_breakdown,
            "dry_run": dry_run,
            "processing_time": f"{duration.total_seconds():.2f}s",
            "message": f"Cleanup completed: {deleted_count} non-APPROVED products {'would be' if dry_run else ''} deleted"
        }
