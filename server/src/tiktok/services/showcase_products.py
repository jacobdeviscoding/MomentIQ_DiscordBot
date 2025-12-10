import uuid
from typing import Dict, List, Optional, Any
from django.db import transaction
from core.logger import logger
from tiktok.models import TTCreator, ShowcaseProduct
from integration.tiktok import CreatorAPI


class ShowcaseProductService:
    """
    Service class to handle TikTok Showcase Products operations.
    """

    def __init__(self):
        self.creator_api = CreatorAPI()

    def sync_showcase_products_for_creator(self, discord_id: str, skip_deletion: bool = False, use_upsert: bool = True) -> Dict[str, Any]:
        """
        Sync showcase products for a specific creator from TikTok API.

        NEW BEHAVIOR (use_upsert=True - default):
        - Keeps existing showcase products
        - Updates existing products with new commission rates
        - Adds new products that don't exist yet
        - Builds up complete product list over time (works around 2000 product API limit)

        LEGACY BEHAVIOR (use_upsert=False):
        - Deletes all existing products
        - Creates new products from API response

        Args:
            discord_id: Discord ID of the creator
            skip_deletion: If True, skips deleting existing products (only used in legacy mode)
            use_upsert: If True, uses upsert logic to preserve historical products (default: True)

        Returns:
            Dict containing sync results
        """
        try:
            # Get creator from database
            try:
                creator = TTCreator.objects.get(discord_id=discord_id)
            except TTCreator.DoesNotExist:
                # Try to find creator by discord_id field (User model)
                from core.models import User
                try:
                    user = User.objects.get(discord_id=discord_id)
                    creator = TTCreator.objects.get(discord_id=user)
                    logger.info(f"✅ Found creator via User lookup: {creator.username}")
                except (User.DoesNotExist, TTCreator.DoesNotExist):
                    logger.error(f"❌ No creator found for Discord ID: {discord_id}")
                    logger.info(f"💡 Available creators in database:")
                    available_creators = TTCreator.objects.select_related('discord_id').all()[:5]
                    for c in available_creators:
                        logger.info(f"   - Creator: {c.username}, Discord ID: {c.discord_id.discord_id if c.discord_id else 'None'}")
                    raise TTCreator.DoesNotExist(f"Creator not found for Discord ID: {discord_id}")

            # Fetch showcase products from TikTok API
            logger.info(f"🔄 Syncing showcase products for creator {creator.username} (Discord ID: {discord_id})")

            try:
                showcase_products_data = self.creator_api.get_the_showcase_products(discord_id=discord_id)
            except Exception as api_error:
                logger.error(f"❌ TikTok API error for creator {creator.username}: {api_error}")
                return {
                    'success': False,
                    'message': f'TikTok API error: {str(api_error)}',
                    'saved_count': 0,
                    'updated_count': 0,
                    'total_from_api': 0,
                    'creator_username': creator.username
                }

            if not showcase_products_data:
                logger.warning(f"⚠️ No showcase products data returned for creator {discord_id}")
                return {
                    'success': False,
                    'message': 'No showcase products data returned from API',
                    'saved_count': 0,
                    'updated_count': 0,
                    'total_from_api': 0
                }

            # Generate sync run ID for this operation
            sync_run_id = str(uuid.uuid4())[:8]

            # Track existing count for stats
            existing_count = ShowcaseProduct.objects.filter(creator=creator).count()

            # Use new upsert logic (preserves historical products)
            if use_upsert:
                return self._sync_with_upsert(
                    creator=creator,
                    discord_id=discord_id,
                    showcase_products_data=showcase_products_data,
                    sync_run_id=sync_run_id,
                    existing_count=existing_count
                )

            # LEGACY: Delete and recreate approach
            if not skip_deletion:
                if existing_count > 0:
                    ShowcaseProduct.objects.filter(creator=creator).delete()
                else:
                    logger.info(f"📝 No existing showcase products found for creator {creator.username}")
            else:
                logger.info(f"⏭️ Skipping deletion for creator {creator.username} (bulk deletion already performed)")

            saved_count = 0

            logger.info(f"📦 Processing {len(showcase_products_data)} showcase products from API")

            for product_data in showcase_products_data:
                try:
                    product_id = product_data.get('id')
                    if not product_id:
                        logger.warning(f"⚠️ Skipping product with no ID: {product_data}")
                        continue

                    # Extract fields from API response
                    commission_info = product_data.get('commission', {})
                    commission_rate = commission_info.get('rate')
                    collaboration_info = product_data.get('collaboration', {})
                    collaboration_id = collaboration_info.get('id', '')
                    main_images = product_data.get('main_images', [])
                    main_image = main_images[0].get('url', '') if main_images else ''

                    try:
                        ShowcaseProduct.objects.create(
                            creator=creator,
                            product_id=str(product_id),
                            discord_id=discord_id,
                            commission_rate=commission_rate,
                            collaboration_id=(collaboration_id or '')[:100],
                            main_image=(main_image or '')[:500],
                            sync_run_id=sync_run_id,
                        )
                        saved_count += 1
                    except Exception as db_error:
                        logger.error(f"❌ Database error saving product {product_id}: {db_error}")
                        continue

                except Exception as e:
                    logger.error(f"❌ Error processing showcase product {product_data.get('id', 'unknown')}: {e}")
                    continue

            logger.info(f"✅ Showcase products sync completed for {creator.username}: {saved_count} new products created (replaced {existing_count} old products)")

            return {
                'success': True,
                'message': f'Successfully synced showcase products for {creator.username}',
                'saved_count': saved_count,
                'updated_count': 0,
                'removed_count': existing_count,
                'total_from_api': len(showcase_products_data),
                'creator_username': creator.username,
                'sync_run_id': sync_run_id
            }
            
        except TTCreator.DoesNotExist:
            logger.error(f"❌ Creator not found for Discord ID: {discord_id}")
            return {
                'success': False,
                'message': f'Creator not found for Discord ID: {discord_id}',
                'saved_count': 0,
                'updated_count': 0,
                'total_from_api': 0
            }
        except Exception as e:
            logger.error(f"❌ Error syncing showcase products for {discord_id}: {e}")
            return {
                'success': False,
                'message': f'Error syncing showcase products: {str(e)}',
                'saved_count': 0,
                'updated_count': 0,
                'total_from_api': 0
            }

    def _sync_with_upsert(self, creator, discord_id: str, showcase_products_data: list,
                          sync_run_id: str, existing_count: int) -> Dict[str, Any]:
        """
        Sync showcase products using upsert logic (update existing, add new).

        This method preserves historical products and allows building up a complete
        product list over time, working around the TikTok API's 2000 product limit.

        Args:
            creator: TTCreator instance
            discord_id: Discord ID of the creator
            showcase_products_data: List of product data from TikTok API
            sync_run_id: Unique ID for this sync run
            existing_count: Number of existing products before sync

        Returns:
            Dict containing sync results
        """
        saved_count = 0
        updated_count = 0
        unchanged_count = 0
        errors = []

        logger.info(f"📦 Processing {len(showcase_products_data)} showcase products with UPSERT logic")
        logger.info(f"📊 Existing products before sync: {existing_count}")

        with transaction.atomic():
            for product_data in showcase_products_data:
                try:
                    product_id = product_data.get('id')
                    if not product_id:
                        logger.warning(f"⚠️ Skipping product with no ID: {product_data}")
                        continue

                    # Extract fields from API response (handle None values)
                    commission_info = product_data.get('commission') or {}
                    commission_rate = commission_info.get('rate')
                    collaboration_info = product_data.get('collaboration') or {}
                    collaboration_id = (collaboration_info.get('id', '') or '')[:100]
                    main_images = product_data.get('main_images') or []
                    main_image = (main_images[0].get('url', '') if main_images else '')[:500]

                    # Try to get existing product
                    try:
                        existing_product = ShowcaseProduct.objects.get(
                            creator=creator,
                            product_id=str(product_id)
                        )

                        # Check if anything changed
                        changed = False
                        if existing_product.commission_rate != commission_rate:
                            existing_product.commission_rate = commission_rate
                            changed = True
                        if existing_product.collaboration_id != collaboration_id:
                            existing_product.collaboration_id = collaboration_id
                            changed = True
                        if existing_product.main_image != main_image:
                            existing_product.main_image = main_image
                            changed = True

                        if changed:
                            existing_product.sync_run_id = sync_run_id
                            existing_product.save()
                            updated_count += 1
                        else:
                            # Just update sync_run_id to mark as seen in this run
                            existing_product.sync_run_id = sync_run_id
                            existing_product.save(update_fields=['sync_run_id', 'last_synced_at'])
                            unchanged_count += 1

                    except ShowcaseProduct.DoesNotExist:
                        # Create new product
                        ShowcaseProduct.objects.create(
                            creator=creator,
                            product_id=str(product_id),
                            discord_id=discord_id,
                            commission_rate=commission_rate,
                            collaboration_id=collaboration_id,
                            main_image=main_image,
                            sync_run_id=sync_run_id,
                        )
                        saved_count += 1

                except Exception as e:
                    error_msg = f"Error processing product {product_data.get('id', 'unknown')}: {e}"
                    logger.error(f"❌ {error_msg}")
                    errors.append(error_msg)
                    continue

        # Calculate final stats
        final_count = ShowcaseProduct.objects.filter(creator=creator).count()
        new_products_retained = final_count - existing_count

        logger.info(f"✅ Showcase products UPSERT sync completed for {creator.username}:")
        logger.info(f"   📥 From API: {len(showcase_products_data)}")
        logger.info(f"   ✨ New products added: {saved_count}")
        logger.info(f"   🔄 Products updated: {updated_count}")
        logger.info(f"   ⏭️ Products unchanged: {unchanged_count}")
        logger.info(f"   📊 Total products now: {final_count} (was {existing_count}, net change: {new_products_retained:+d})")

        return {
            'success': True,
            'message': f'Successfully synced showcase products for {creator.username} (upsert mode)',
            'saved_count': saved_count,
            'updated_count': updated_count,
            'unchanged_count': unchanged_count,
            'removed_count': 0,  # No products removed in upsert mode
            'total_from_api': len(showcase_products_data),
            'existing_before_sync': existing_count,
            'total_after_sync': final_count,
            'net_change': new_products_retained,
            'creator_username': creator.username,
            'sync_run_id': sync_run_id,
            'mode': 'upsert',
            'errors': errors if errors else None
        }

    def get_showcase_products_for_creator(self, discord_id: str) -> List[ShowcaseProduct]:
        """
        Get all showcase products for a creator from database.
        
        Args:
            discord_id: Discord ID of the creator
            
        Returns:
            List of ShowcaseProduct objects
        """
        try:
            creator = TTCreator.objects.get(discord_id=discord_id)
            return ShowcaseProduct.objects.filter(creator=creator).order_by('-last_synced_at')
        except TTCreator.DoesNotExist:
            logger.error(f"❌ Creator not found for Discord ID: {discord_id}")
            return []
    
    def get_commission_rate_for_product(self, discord_id: str, product_id: str) -> Optional[int]:
        """
        Get commission rate for a specific product in creator's showcase.
        
        Args:
            discord_id: Discord ID of the creator
            product_id: Product ID to look up
            
        Returns:
            Commission rate as integer (e.g., 3000 for 30.00%) or None if not found
        """
        try:
            showcase_product = ShowcaseProduct.objects.get(
                discord_id=discord_id,
                product_id=str(product_id)
            )
            return showcase_product.commission_rate
        except ShowcaseProduct.DoesNotExist:
            logger.debug(f"🔍 No showcase product found for creator {discord_id}, product {product_id}")
            return None
        except Exception as e:
            logger.error(f"❌ Error getting commission rate for {discord_id}, product {product_id}: {e}")
            return None
    
    def get_commission_rates_map_for_creator(self, discord_id: str) -> Dict[str, int]:
        """
        Get a mapping of product_id -> commission_rate for all showcase products of a creator.

        ✅ FIXED: Now returns commission rates directly from ShowcaseProduct table
        (the CORRECT source for creator commission rates).

        Args:
            discord_id: Discord ID of the creator

        Returns:
            Dict mapping product_id to commission_rate from ShowcaseProduct table
        """
        try:
            # Get commission rates directly from ShowcaseProduct table
            showcase_products = ShowcaseProduct.objects.filter(
                discord_id=discord_id,
                commission_rate__isnull=False
            ).values('product_id', 'commission_rate')

            if not showcase_products:
                logger.debug(f"🔍 No showcase products found for creator {discord_id}")
                return {}

            # Create mapping from ShowcaseProduct table (the CORRECT source)
            commission_rates_map = {
                str(product['product_id']): product['commission_rate']
                for product in showcase_products
            }

            logger.debug(f"📊 Found commission rates for {len(commission_rates_map)} showcase products (creator: {discord_id})")

            # Log sample commission rates for debugging
            for product_id, rate in list(commission_rates_map.items())[:3]:
                logger.debug(f"💰 Product {product_id}: {rate} ({rate/100:.2f}%) from ShowcaseProduct table")

            return commission_rates_map

        except Exception as e:
            logger.error(f"❌ Error getting commission rates map for {discord_id}: {e}")
            return {}
