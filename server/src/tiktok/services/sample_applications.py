from typing import List, Dict, Any, Optional
from django.db import transaction
from core.logger import logger
from ..models import SampleApplication, TTCreator
from core.models import User


class SampleApplicationService:
    """Service to handle sample application database operations."""
    
    def save_sample_applications(
        self, 
        discord_id: str, 
        sample_applications_data: List[Dict[str, Any]]
    ) -> int:
        """
        Save sample applications to the database for a specific creator.
        
        Args:
            discord_id: Discord ID of the creator
            sample_applications_data: List of sample application data from TikTok API
            
        Returns:
            Number of sample applications saved/updated
        """
        try:
            # Get the creator
            user = User.objects.get(discord_id=discord_id)
            creator = TTCreator.objects.get(discord_id=user)
            
            saved_count = 0
            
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
                            # If it's a string, split by comma and strip whitespace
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
                        action = "Created" if created else "Updated"
                        logger.debug(f"{action} sample application: {sample_app_id} for creator {creator.username}")
                        
                    except Exception as e:
                        logger.error(f"Error saving individual sample application {app_data.get('id', 'unknown')}: {e}")
                        continue
            
            logger.info(f"Successfully saved/updated {saved_count} sample applications for creator {creator.username}")
            return saved_count
            
        except User.DoesNotExist:
            logger.error(f"User with discord_id {discord_id} not found")
            raise
        except TTCreator.DoesNotExist:
            logger.error(f"TTCreator with discord_id {discord_id} not found")
            raise
        except Exception as e:
            logger.error(f"Error saving sample applications for discord_id {discord_id}: {e}")
            raise
    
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
