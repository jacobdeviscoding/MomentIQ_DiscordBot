from typing import List, Dict, Any, Optional
from django.db import transaction, models
from django.utils import timezone
from core.logger import logger
from ..models import SampleApplication, NewSampleApplication, TTCreator
from core.models import User
import uuid


class SampleApplicationService:
    """Service to handle sample application database operations."""
    
    def save_sample_applications(
        self,
        discord_id: str,
        sample_applications_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Save sample applications to the database and detect NEW ones.

        IMPORTANT LOGIC:
        - First time running API: Save all applications, report 0 NEW (baseline)
        - Subsequent runs: Compare with existing, report only truly NEW applications

        Args:
            discord_id: Discord ID of the creator
            sample_applications_data: List of sample application data from TikTok API

        Returns:
            Dictionary with save results and NEW applications info
        """
        try:
            # Get the creator
            user = User.objects.get(discord_id=discord_id)
            creator = TTCreator.objects.get(discord_id=user)

            # STEP 0: Sync showcase products first to ensure we have up-to-date commission rates
            logger.info(f"🔄 Syncing showcase products for {creator.username} before processing sample applications")
            showcase_sync_result = self.sync_showcase_products_for_creator(discord_id)
            if showcase_sync_result['success']:
                logger.info(f"✅ Showcase products synced: {showcase_sync_result['saved_count']} created, {showcase_sync_result['updated_count']} updated")
            else:
                logger.warning(f"⚠️ Showcase products sync failed, continuing with sample applications: {showcase_sync_result['message']}")

            # STEP 1: Get existing sample application IDs from database BEFORE saving
            existing_app_ids = set(
                str(app_id) for app_id in SampleApplication.objects.filter(creator=creator)
                .values_list('sample_application_id', flat=True)
            )

            # Check if this is the first time running for this creator
            is_first_time = len(existing_app_ids) == 0

            logger.info(f"📊 Creator {creator.username}: {'First time sync' if is_first_time else 'Subsequent sync'}")
            logger.info(f"📊 Existing applications in DB: {len(existing_app_ids)}")
            logger.info(f"📊 Applications from API: {len(sample_applications_data)}")

            # STEP 2: Find NEW sample applications (only if NOT first time)
            new_applications = []
            new_app_ids = []
            new_product_ids = []

            if not is_first_time:
                # Only check for NEW applications if we have existing data
                for app_data in sample_applications_data:
                    app_id = app_data.get('id')
                    # Ensure consistent string comparison
                    app_id_str = str(app_id) if app_id else None
                    if app_id_str and app_id_str not in existing_app_ids:
                        new_applications.append(app_data)
                        new_app_ids.append(app_id_str)

                        # Extract product ID
                        sample_product = app_data.get('sample_product', {})
                        product_id = sample_product.get('id')
                        if product_id:
                            new_product_ids.append(product_id)

            # STEP 3: Log results based on whether it's first time or not
            if is_first_time:
                logger.info(f"🏁 FIRST TIME SYNC for creator {creator.username} (Discord ID: {discord_id})")
                logger.info(f"📊 Saving {len(sample_applications_data)} applications as baseline (0 NEW applications)")
            else:
                if new_applications:
                    logger.info(f"🆕 FOUND {len(new_applications)} NEW sample applications for creator {creator.username} (Discord ID: {discord_id})")
                    logger.info(f"🆔 NEW Application IDs: {new_app_ids}")
                    logger.info(f"🛍️ NEW Product IDs: {new_product_ids}")

                    # Log detailed info for each new application
                    for app in new_applications:
                        sample_product = app.get('sample_product', {})
                        sku_names = sample_product.get('sku_sale_property_value_names', [])
                        logger.info(f"   📋 NEW: App ID: {app.get('id')} | Product ID: {sample_product.get('id')} | Status: {app.get('status')} | SKU: {sample_product.get('sku_id')} | Properties: {sku_names}")
                else:
                    logger.info(f"✅ No new sample applications found for creator {creator.username} (Discord ID: {discord_id}). Total from API: {len(sample_applications_data)}, Existing in DB: {len(existing_app_ids)}")

            # STEP 4: Save all applications to database
            saved_count = 0
            sync_run_id = str(uuid.uuid4())[:8]  # Short ID for this sync run

            with transaction.atomic():
                for app_data in sample_applications_data:
                    try:
                        # Extract sample application data
                        sample_app_id = app_data.get('id')
                        sample_product = app_data.get('sample_product', {})
                        sample_product_id = sample_product.get('id')
                        sku_id = sample_product.get('sku_id')
                        sku_property_names = sample_product.get('sku_sale_property_value_names', [])

                        # Handle sku_property_names - ensure it's a list
                        if isinstance(sku_property_names, str):
                            sku_property_names = [name.strip() for name in sku_property_names.split(',')]
                        elif not isinstance(sku_property_names, list):
                            sku_property_names = []

                        main_order_id = app_data.get('main_order_id', '0')
                        activity_id = app_data.get('activity_id')
                        status = app_data.get('status')

                        # Extract creator fulfillment data
                        creator_fulfillment = app_data.get('creator_fulfillment', {})
                        fulfillment_id = creator_fulfillment.get('id')
                        expiration_time = creator_fulfillment.get('expiration_time')
                        total_suspend_duration = creator_fulfillment.get('total_suspend_duration')
                        fulfillment_status = creator_fulfillment.get('status')
                        bound_product_status = creator_fulfillment.get('bound_product_status')

                        # Skip if essential data is missing
                        if not sample_app_id or not sample_product_id:
                            logger.warning(f"Skipping sample application with missing ID data: {app_data}")
                            continue

                        # Create or update the sample application
                        sample_app, created = SampleApplication.objects.update_or_create(
                            creator=creator,
                            sample_application_id=sample_app_id,
                            defaults={
                                'sample_product_id': sample_product_id,
                                'sku_id': sku_id or '',
                                'sku_sale_property_value_names': sku_property_names,
                                'main_order_id': main_order_id,
                                'activity_id': activity_id,
                                'status': status or '',
                                'creator_fulfillment_id': fulfillment_id,
                                'expiration_time': expiration_time,
                                'total_suspend_duration': total_suspend_duration,
                                'fulfillment_status': fulfillment_status,
                                'bound_product_status': bound_product_status,
                            }
                        )

                        saved_count += 1

                    except Exception as e:
                        logger.error(f"Error saving individual sample application {app_data.get('id', 'unknown')}: {e}")
                        continue

            logger.info(f"Successfully saved/updated {saved_count} sample applications for creator {creator.username}")

            # STEP 5: Save NEW applications to NewSampleApplication model
            # First time: Save ALL applications (everything is "new")
            # Subsequent times: Save only NEW applications (detected by comparison)
            applications_to_save_as_new = new_applications if not is_first_time else sample_applications_data

            if applications_to_save_as_new:
                new_saved_count = 0

                # STEP 5.1: Get commission rates from showcase products
                commission_rates = self._get_commission_rates_for_creator(discord_id)
                logger.info(f"📊 Retrieved commission rates for {len(commission_rates)} showcase products")

                if is_first_time:
                    logger.info(f"🎯 FIRST DAY: Saving ALL {len(applications_to_save_as_new)} sample applications to NewSampleApplication table")
                else:
                    logger.info(f"🔄 SUBSEQUENT DAY: Saving {len(applications_to_save_as_new)} NEW sample applications to NewSampleApplication table")

                for app_data in applications_to_save_as_new:
                    try:
                        sample_app_id = app_data.get('id')
                        sample_product = app_data.get('sample_product', {})
                        sample_product_id = sample_product.get('id')

                        # Get the corresponding SampleApplication record
                        sample_app_record = SampleApplication.objects.get(
                            creator=creator,
                            sample_application_id=str(sample_app_id)
                        )

                        # Get commission rate for this product
                        commission_rate = commission_rates.get(str(sample_product_id))
                        if commission_rate:
                            logger.info(f"💰 Found commission rate {commission_rate} for product {sample_product_id}")
                        else:
                            logger.warning(f"⚠️ No commission rate found for product {sample_product_id}")

                        # Create NewSampleApplication record
                        new_sample_app, created = NewSampleApplication.objects.get_or_create(
                            creator=creator,
                            sample_application_id=str(sample_app_id),
                            defaults={
                                'discord_id': discord_id,
                                'sample_product_id': str(sample_product_id) if sample_product_id else '',
                                'sku_id': sample_product.get('sku_id', ''),
                                'product_title': sample_product.get('title', ''),
                                'status': app_data.get('status', ''),
                                'sku_sale_property_value_names': sample_product.get('sku_sale_property_value_names', []),
                                'commission_rate': commission_rate,
                                'sync_run_id': sync_run_id,
                                'sample_application_record': sample_app_record,
                            }
                        )

                        if created:
                            new_saved_count += 1
                            logger.info(f"💾 Saved NEW sample application to NewSampleApplication: {sample_app_id}")

                    except SampleApplication.DoesNotExist:
                        logger.error(f"Could not find SampleApplication record for ID {sample_app_id}")
                        continue
                    except Exception as e:
                        logger.error(f"Error saving NEW sample application {sample_app_id}: {e}")
                        continue

                logger.info(f"🆕 Saved {new_saved_count} NEW sample applications to NewSampleApplication model")

                # STEP 5.2: Fetch missing commission rates from Open Collaboration Products API
                logger.info(f"🔄 Checking for products with missing commission rates...")
                missing_rates_result = self.fetch_and_update_missing_commission_rates(discord_id)
                if missing_rates_result['success']:
                    if missing_rates_result['updated_count'] > 0:
                        logger.info(f"✅ Updated {missing_rates_result['updated_count']} commission rates from Open Collaboration API")
                    else:
                        logger.info(f"ℹ️ No commission rates updated (missing: {missing_rates_result['missing_count']}, fetched: {missing_rates_result.get('fetched_count', 0)})")
                else:
                    logger.warning(f"⚠️ Failed to fetch missing commission rates: {missing_rates_result['message']}")

            # Return comprehensive results with NEW applications info
            # For first time: new_count = all applications (everything is new)
            # For subsequent times: new_count = only truly new applications
            actual_new_count = len(sample_applications_data) if is_first_time else len(new_applications)
            actual_new_app_ids = [app.get('id') for app in sample_applications_data] if is_first_time else new_app_ids
            actual_new_product_ids = [app.get('sample_product', {}).get('id') for app in sample_applications_data if app.get('sample_product', {}).get('id')] if is_first_time else new_product_ids

            return {
                'saved_count': saved_count,
                'new_count': actual_new_count,
                'new_application_ids': actual_new_app_ids,
                'new_product_ids': actual_new_product_ids,
                'creator_username': creator.username,
                'total_from_api': len(sample_applications_data),
                'existing_count': len(existing_app_ids),
                'is_first_time': is_first_time,
                'saved_to_new_table': len(applications_to_save_as_new) if applications_to_save_as_new else 0
            }

        except User.DoesNotExist:
            logger.error(f"User with discord_id {discord_id} not found")
            return {'error': 'User not found', 'saved_count': 0, 'new_count': 0}
        except TTCreator.DoesNotExist:
            logger.error(f"TTCreator with discord_id {discord_id} not found")
            return {'error': 'Creator not found', 'saved_count': 0, 'new_count': 0}
        except Exception as e:
            logger.error(f"Error saving sample applications for discord_id {discord_id}: {e}")
            return {'error': str(e), 'saved_count': 0, 'new_count': 0}
    
    def get_sample_applications_for_creator(
        self, 
        discord_id: str, 
        status_filter: Optional[List[str]] = None
    ) -> List[SampleApplication]:
        """
        Get sample applications from database for a specific creator.
        
        Args:
            discord_id: Discord ID of the creator
            status_filter: Optional list of statuses to filter by
            
        Returns:
            List of SampleApplication objects
        """
        try:
            user = User.objects.get(discord_id=discord_id)
            creator = TTCreator.objects.get(discord_id=user)
            
            queryset = SampleApplication.objects.filter(creator=creator)
            
            if status_filter:
                queryset = queryset.filter(status__in=status_filter)
            
            return queryset.order_by('-created_at')
            
        except (User.DoesNotExist, TTCreator.DoesNotExist):
            logger.warning(f"Creator with discord_id {discord_id} not found")
            return []
        except Exception as e:
            logger.error(f"Error retrieving sample applications for discord_id {discord_id}: {e}")
            return []
    
    def get_sample_application_ids_for_creator(self, discord_id: str) -> List[str]:
        """
        Get list of sample application IDs for a creator.
        
        Args:
            discord_id: Discord ID of the creator
            
        Returns:
            List of sample application IDs
        """
        sample_apps = self.get_sample_applications_for_creator(discord_id)
        return [app.sample_application_id for app in sample_apps]
    
    def get_sample_product_ids_for_creator(self, discord_id: str) -> List[str]:
        """
        Get list of sample product IDs for a creator.

        Args:
            discord_id: Discord ID of the creator

        Returns:
            List of sample product IDs
        """
        sample_apps = self.get_sample_applications_for_creator(discord_id)
        return [app.sample_product_id for app in sample_apps]

    def _get_commission_rates_for_creator(self, discord_id: str) -> dict:
        """
        Get commission rates for all showcase products for a creator from the database.
        This method now uses the ShowcaseProduct model instead of calling the API directly.

        Args:
            discord_id: Discord ID of the creator

        Returns:
            Dict mapping product_id -> commission_rate
        """
        try:
            from tiktok.services.showcase_products import ShowcaseProductService

            showcase_service = ShowcaseProductService()
            commission_rates = showcase_service.get_commission_rates_map_for_creator(discord_id)

            logger.info(f"📊 Found commission rates for {len(commission_rates)} products from database")

            # Log some debug info about the commission rates
            # for product_id, rate in commission_rates.items():
            #     logger.debug(f"💰 Product {product_id}: {rate} commission rate")

            return commission_rates

        except Exception as e:
            logger.error(f"Error getting commission rates for creator {discord_id}: {e}")
            return {}

    def sync_showcase_products_for_creator(self, discord_id: str) -> Dict[str, Any]:
        """
        Sync showcase products for a creator before syncing sample applications.
        This ensures we have up-to-date commission rates in the database.

        Args:
            discord_id: Discord ID of the creator

        Returns:
            Dict containing sync results
        """
        try:
            from tiktok.services.showcase_products import ShowcaseProductService

            showcase_service = ShowcaseProductService()
            result = showcase_service.sync_showcase_products_for_creator(discord_id)

            if result['success']:
                logger.info(f"✅ Showcase products synced for {discord_id}: {result['saved_count']} created, {result['updated_count']} updated")
            else:
                logger.warning(f"⚠️ Failed to sync showcase products for {discord_id}: {result['message']}")

            return result

        except Exception as e:
            logger.error(f"❌ Error syncing showcase products for {discord_id}: {e}")
            return {
                'success': False,
                'message': f'Error syncing showcase products: {str(e)}',
                'saved_count': 0,
                'updated_count': 0,
                'total_from_api': 0
            }

    def get_missing_commission_rate_products(self, discord_id: str, hours_back: int = 24) -> list:
        """
        Get list of product IDs that have no commission rate (N/A) for a creator.
        Only returns products created within the last X hours (default 24).

        Args:
            discord_id: Discord ID of the creator
            hours_back: Only look at products created in the last X hours (default: 24)

        Returns:
            List of product IDs with missing commission rates
        """
        try:
            from tiktok.models import NewSampleApplication
            from django.utils import timezone
            from datetime import timedelta

            # Calculate cutoff time
            cutoff_time = timezone.now() - timedelta(hours=hours_back)

            # Get NewSampleApplication records with null commission_rate
            # that were created in the last X hours
            missing_apps = NewSampleApplication.objects.filter(
                discord_id=discord_id,
                commission_rate__isnull=True,
                created_at__gte=cutoff_time  # Only recent products
            ).values_list('sample_product_id', flat=True)

            product_ids = list(set([pid for pid in missing_apps if pid]))
            logger.info(f"Found {len(product_ids)} products with missing commission rates for creator {discord_id} (last {hours_back} hours)")
            return product_ids

        except Exception as e:
            logger.error(f"Error getting products with missing commission rates: {e}")
            return []

    def update_commission_rates_from_open_collab(self, discord_id: str, products_data: list) -> dict:
        """
        Update commission rates for NewSampleApplication records using data from
        the open collaboration products API.

        Response structure from API:
        {
            "id": "1731704345428267282",
            "commission": {
                "amount": "9.98 - 24.00",
                "currency": "USD",
                "rate": 500  # 500 = 5%
            },
            ...
        }

        Args:
            discord_id: Discord ID of the creator
            products_data: List of product data from open collaboration API

        Returns:
            Dict with update statistics
        """
        try:
            from tiktok.models import NewSampleApplication

            updated_count = 0
            errors = []

            for product in products_data:
                # Product ID is in 'id' field
                product_id = str(product.get('id', ''))

                # Commission rate is nested under 'commission.rate'
                commission = product.get('commission') or {}
                commission_rate = commission.get('rate')

                if not product_id or commission_rate is None:
                    logger.debug(f"Skipping product {product_id}: no commission rate found")
                    continue

                try:
                    # Update all NewSampleApplication records with this product_id
                    updated = NewSampleApplication.objects.filter(
                        discord_id=discord_id,
                        sample_product_id=product_id,
                        commission_rate__isnull=True
                    ).update(commission_rate=commission_rate)

                    if updated > 0:
                        # Rate is in basis points (500 = 5%, 1500 = 15%)
                        rate_percent = commission_rate / 100
                        logger.info(f"💰 Updated commission rate {commission_rate} ({rate_percent}%) for product {product_id} ({updated} records)")
                        updated_count += updated

                except Exception as e:
                    errors.append(f"Error updating product {product_id}: {str(e)}")
                    logger.error(f"Error updating commission rate for product {product_id}: {e}")

            return {
                'success': True,
                'updated_count': updated_count,
                'errors': errors
            }

        except Exception as e:
            logger.error(f"Error updating commission rates from open collab: {e}")
            return {
                'success': False,
                'updated_count': 0,
                'errors': [str(e)]
            }

    def fetch_and_update_missing_commission_rates(self, discord_id: str, hours_back: int = 24, batch_size: int = 20) -> dict:
        """
        Fetch commission rates from Open Collaboration Products API for products
        that have N/A (null) commission rates and update them in the database.

        Only fetches for products created in the last X hours (default: 24) to avoid
        URL length limits. Also batches API calls to avoid request size limits.

        Args:
            discord_id: Discord ID of the creator
            hours_back: Only look at products created in the last X hours (default: 24)
            batch_size: Maximum number of product IDs per API call (default: 20)

        Returns:
            Dict with fetch and update statistics
        """
        try:
            from integration.tiktok import CreatorAPI

            # Step 1: Get product IDs with missing commission rates (only recent ones)
            missing_product_ids = self.get_missing_commission_rate_products(discord_id, hours_back=hours_back)

            if not missing_product_ids:
                logger.info(f"✅ No products with missing commission rates for creator {discord_id} (last {hours_back} hours)")
                return {
                    'success': True,
                    'message': 'No products with missing commission rates',
                    'missing_count': 0,
                    'updated_count': 0
                }

            logger.info(f"🔍 Found {len(missing_product_ids)} products with missing commission rates for creator {discord_id} (last {hours_back} hours)")
            logger.info(f"🔍 Product IDs: {missing_product_ids}")

            # Step 2: Batch the API calls to avoid URL length limits
            creator_api = CreatorAPI()
            all_products = []
            total_batches = (len(missing_product_ids) + batch_size - 1) // batch_size

            for i in range(0, len(missing_product_ids), batch_size):
                batch = missing_product_ids[i:i + batch_size]
                batch_num = (i // batch_size) + 1
                logger.info(f"📡 Calling Open Collaboration API batch {batch_num}/{total_batches} ({len(batch)} products)")

                try:
                    result = creator_api.get_open_collaboration_products(
                        discord_id=discord_id,
                        product_ids=batch
                    )

                    # Check API response
                    api_code = result.get('code', 0)
                    if api_code != 0:
                        error_message = result.get('message', 'Unknown API error')
                        logger.warning(f"⚠️ Batch {batch_num} API error: {error_message}")
                        continue

                    # Extract products from response
                    data = result.get('data') or {}
                    products = data.get('products') or []
                    all_products.extend(products)
                    logger.info(f"   ✅ Batch {batch_num}: received {len(products)} products")

                except Exception as api_error:
                    logger.warning(f"⚠️ Batch {batch_num} failed: {api_error}")
                    continue

            if not all_products:
                logger.warning(f"⚠️ Open Collaboration Products API returned no products for creator {discord_id}")
                return {
                    'success': True,
                    'message': 'API returned no products',
                    'missing_count': len(missing_product_ids),
                    'updated_count': 0
                }

            logger.info(f"📦 Received total {len(all_products)} products from Open Collaboration API")

            # Step 3: Update commission rates in database
            update_result = self.update_commission_rates_from_open_collab(discord_id, all_products)

            return {
                'success': True,
                'message': f"Updated {update_result['updated_count']} commission rates",
                'missing_count': len(missing_product_ids),
                'fetched_count': len(all_products),
                'updated_count': update_result['updated_count'],
                'errors': update_result.get('errors', [])
            }

        except Exception as e:
            logger.error(f"❌ Error fetching and updating missing commission rates: {e}")
            return {
                'success': False,
                'message': str(e),
                'missing_count': 0,
                'updated_count': 0
            }
