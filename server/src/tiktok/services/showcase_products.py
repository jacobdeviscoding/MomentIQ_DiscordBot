import uuid
from typing import Dict, List, Optional, Any
from core.logger import logger
from tiktok.models import TTCreator, ShowcaseProduct
from integration.tiktok import CreatorAPI


class ShowcaseProductService:
    """
    Service class to handle TikTok Showcase Products operations.
    """
    
    def __init__(self):
        self.creator_api = CreatorAPI()
    
    def sync_showcase_products_for_creator(self, discord_id: str) -> Dict[str, Any]:
        """
        Sync showcase products for a specific creator from TikTok API.
        
        Args:
            discord_id: Discord ID of the creator
            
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

            # STEP 1: Clear existing showcase products for this creator
            existing_count = ShowcaseProduct.objects.filter(creator=creator).count()
            if existing_count > 0:
                logger.info(f"🗑️ Removing {existing_count} existing showcase products for creator {creator.username}")
                ShowcaseProduct.objects.filter(creator=creator).delete()

            saved_count = 0
            updated_count = 0  # This will always be 0 now since we delete old data

            logger.info(f"📦 Processing {len(showcase_products_data)} showcase products from API")
            
            for product_data in showcase_products_data:
                try:
                    product_id = product_data.get('id')
                    if not product_id:
                        logger.warning(f"⚠️ Skipping product with no ID: {product_data}")
                        continue
                    
                    # Extract commission rate from nested structure
                    commission_info = product_data.get('commission', {})
                    commission_rate = commission_info.get('rate')
                    
                    # Extract other product details
                    title = product_data.get('title', '')
                    image_url = product_data.get('image', '')
                    price = product_data.get('price', '')
                    status = product_data.get('status', '')
                    shop_name = product_data.get('shop_name', '')
                    shop_id = product_data.get('shop_id', '')
                    
                    # Extract collaboration_id if available
                    collaboration_id = product_data.get('collaboration_id', '')
                    
                    # Create new showcase product record (old ones were deleted)
                    try:
                        # Safely truncate fields that might be too long (handle None values)
                        title_truncated = (title or '')[:500]  # Model has max_length=500
                        price_truncated = (price or '')[:100]
                        status_truncated = (status or '')[:100]
                        shop_name_truncated = (shop_name or '')[:255]  # Model has max_length=255
                        collaboration_id_truncated = (collaboration_id or '')[:100]
                        image_url_truncated = (image_url or '')  # URLField has no explicit max_length
                        shop_id_truncated = (shop_id or '')[:100]

                        showcase_product = ShowcaseProduct.objects.create(
                            creator=creator,
                            product_id=str(product_id),
                            discord_id=discord_id,
                            title=title_truncated,
                            commission_rate=commission_rate,
                            collaboration_id=collaboration_id_truncated,
                            image_url=image_url_truncated,
                            price=price_truncated,
                            status=status_truncated,
                            shop_name=shop_name_truncated,
                            shop_id=shop_id_truncated,
                            sync_run_id=sync_run_id,
                        )

                        saved_count += 1
                        logger.debug(f"💾 Created new showcase product: {product_id} - {title_truncated[:50]}")

                        # Log if any fields were truncated
                        if title and len(title) > 500:
                            logger.warning(f"⚠️ Title truncated for product {product_id}: {len(title)} -> 500 chars")
                        if price and len(price) > 100:
                            logger.warning(f"⚠️ Price truncated for product {product_id}: {len(price)} -> 100 chars")
                        if status and len(status) > 100:
                            logger.warning(f"⚠️ Status truncated for product {product_id}: {len(status)} -> 100 chars")
                        if shop_name and len(shop_name) > 255:
                            logger.warning(f"⚠️ Shop name truncated for product {product_id}: {len(shop_name)} -> 255 chars")
                        if collaboration_id and len(collaboration_id) > 100:
                            logger.warning(f"⚠️ Collaboration ID truncated for product {product_id}: {len(collaboration_id)} -> 100 chars")
                        if shop_id and len(shop_id) > 100:
                            logger.warning(f"⚠️ Shop ID truncated for product {product_id}: {len(shop_id)} -> 100 chars")

                    except Exception as db_error:
                        logger.error(f"❌ Database error saving product {product_id}: {db_error}")
                        logger.error(f"   Title: '{title}' (length: {len(title) if title else 0})")
                        logger.error(f"   Price: '{price}' (length: {len(price) if price else 0})")
                        logger.error(f"   Status: '{status}' (length: {len(status) if status else 0})")
                        logger.error(f"   Shop name: '{shop_name}' (length: {len(shop_name) if shop_name else 0})")
                        logger.error(f"   Collaboration ID: '{collaboration_id}' (length: {len(collaboration_id) if collaboration_id else 0})")
                        logger.error(f"   Commission rate: {commission_rate}")
                        continue  # Skip this product and continue with others
                        
                except Exception as e:
                    logger.error(f"❌ Error processing showcase product {product_data.get('id', 'unknown')}: {e}")
                    continue
            
            logger.info(f"✅ Showcase products sync completed for {creator.username}: {saved_count} new products created (replaced {existing_count} old products)")

            return {
                'success': True,
                'message': f'Successfully synced showcase products for {creator.username}',
                'saved_count': saved_count,
                'updated_count': 0,  # Always 0 since we replace all data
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
        
        Args:
            discord_id: Discord ID of the creator
            
        Returns:
            Dict mapping product_id to commission_rate
        """
        try:
            showcase_products = ShowcaseProduct.objects.filter(
                discord_id=discord_id,
                commission_rate__isnull=False
            ).values('product_id', 'commission_rate')
            
            return {
                str(product['product_id']): product['commission_rate']
                for product in showcase_products
            }
        except Exception as e:
            logger.error(f"❌ Error getting commission rates map for {discord_id}: {e}")
            return {}
