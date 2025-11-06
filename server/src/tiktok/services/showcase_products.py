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
    
    def sync_showcase_products_for_creator(self, discord_id: str, skip_deletion: bool = False) -> Dict[str, Any]:
        """
        Sync showcase products for a specific creator from TikTok API.

        Args:
            discord_id: Discord ID of the creator
            skip_deletion: If True, skips deleting existing products (useful when bulk deletion was already done)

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

            # STEP 1: Clear existing showcase products for this creator (unless already done in bulk)
            existing_count = 0
            if not skip_deletion:
                existing_count = ShowcaseProduct.objects.filter(creator=creator).count()
                if existing_count > 0:
                    logger.info(f"🗑️ Removing {existing_count} existing showcase products for creator {creator.username}")
                    ShowcaseProduct.objects.filter(creator=creator).delete()
                else:
                    logger.info(f"📝 No existing showcase products found for creator {creator.username}")
            else:
                logger.info(f"⏭️ Skipping deletion for creator {creator.username} (bulk deletion already performed)")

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

                    # Extract collaboration_id from nested structure
                    collaboration_info = product_data.get('collaboration', {})
                    collaboration_id = collaboration_info.get('id', '')

                    # Extract main image (first image from main_images array)
                    main_images = product_data.get('main_images', [])
                    main_image = ''
                    if main_images and len(main_images) > 0:
                        main_image = main_images[0].get('url', '')
                    
                    # Create new showcase product record (old ones were deleted)
                    try:
                        # Safely truncate collaboration_id if needed
                        collaboration_id_truncated = (collaboration_id or '')[:100]

                        # Safely truncate main_image if needed
                        main_image_truncated = (main_image or '')[:500]

                        showcase_product = ShowcaseProduct.objects.create(
                            creator=creator,
                            product_id=str(product_id),
                            discord_id=discord_id,
                            commission_rate=commission_rate,
                            collaboration_id=collaboration_id_truncated,
                            main_image=main_image_truncated,
                            sync_run_id=sync_run_id,
                        )

                        saved_count += 1
                        logger.debug(f"💾 Created new showcase product: {product_id} (commission: {commission_rate}, collaboration: {collaboration_id}, has_image: {bool(main_image)})")

                        # Log if fields were truncated
                        if collaboration_id and len(collaboration_id) > 100:
                            logger.warning(f"⚠️ Collaboration ID truncated for product {product_id}: {len(collaboration_id)} -> 100 chars")
                        if main_image and len(main_image) > 500:
                            logger.warning(f"⚠️ Main image URL truncated for product {product_id}: {len(main_image)} -> 500 chars")

                    except Exception as db_error:
                        logger.error(f"❌ Database error saving product {product_id}: {db_error}")
                        logger.error(f"   Product ID: '{product_id}'")
                        logger.error(f"   Discord ID: '{discord_id}'")
                        logger.error(f"   Commission rate: {commission_rate}")
                        logger.error(f"   Collaboration ID: '{collaboration_id}' (length: {len(collaboration_id) if collaboration_id else 0})")
                        logger.error(f"   Main image: '{main_image[:100]}...' (length: {len(main_image) if main_image else 0})")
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

        ✅ FIXED: Now returns CALCULATED commission rates from CampaignProduct table
        instead of raw rates from ShowcaseProduct table.

        Args:
            discord_id: Discord ID of the creator

        Returns:
            Dict mapping product_id to calculated_commission_rate
        """
        try:
            from tiktok.tables.campaign_products import CampaignProduct

            # Get showcase products for this creator
            showcase_products = ShowcaseProduct.objects.filter(
                discord_id=discord_id,
                commission_rate__isnull=False
            ).values_list('product_id', flat=True)

            if not showcase_products:
                logger.debug(f"🔍 No showcase products found for creator {discord_id}")
                return {}

            # Get calculated commission rates from CampaignProduct table
            campaign_products = CampaignProduct.objects.filter(
                product_id__in=showcase_products,
                calculated_commission_rate__isnull=False
            ).values('product_id', 'calculated_commission_rate')

            commission_rates_map = {
                str(product['product_id']): product['calculated_commission_rate']
                for product in campaign_products
            }

            logger.debug(f"📊 Found calculated commission rates for {len(commission_rates_map)} products (creator: {discord_id})")

            # Log any showcase products that don't have calculated rates
            missing_products = set(str(pid) for pid in showcase_products) - set(commission_rates_map.keys())
            if missing_products:
                logger.warning(f"⚠️ {len(missing_products)} showcase products missing calculated commission rates: {list(missing_products)[:5]}")

            return commission_rates_map

        except Exception as e:
            logger.error(f"❌ Error getting commission rates map for {discord_id}: {e}")
            return {}
