from typing import List, Dict, Any, Optional
from django.utils import timezone
from tiktok.models import Campaign
from core.logger import logger


class CampaignService:
    """Service for managing TikTok campaign data."""
    
    def save_campaigns_from_api(self, campaigns_data: List[Dict[str, Any]], campaign_type: str = "MY_CAMPAIGNS") -> Dict[str, Any]:
        """
        Save or update campaigns from TikTok API response.
        
        Args:
            campaigns_data: List of campaign dictionaries from TikTok API
            campaign_type: Type of campaigns (e.g., "MY_CAMPAIGNS")
            
        Returns:
            Dictionary with save results
        """
        if not campaigns_data:
            logger.warning("⚠️ No campaign data provided to save")
            return {
                "saved_count": 0,
                "updated_count": 0,
                "skipped_count": 0,
                "errors": []
            }
        
        logger.info(f"💾 Starting to save {len(campaigns_data)} campaigns to database")
        
        saved_count = 0
        updated_count = 0
        skipped_count = 0
        errors = []
        
        for i, campaign_data in enumerate(campaigns_data):
            try:
                # Extract required fields
                campaign_id = campaign_data.get('id')
                if not campaign_id:
                    logger.warning(f"⚠️ Campaign at index {i} missing 'id' field, skipping")
                    skipped_count += 1
                    continue
                
                # Prepare campaign data
                # Use campaign_type from individual campaign data if available, otherwise use the parameter
                individual_campaign_type = campaign_data.get('campaign_type', campaign_type)

                campaign_fields = {
                    'name': campaign_data.get('name', ''),
                    'status': campaign_data.get('status', ''),
                    'registration_start_time': campaign_data.get('registration_start_time'),
                    'registration_end_time': campaign_data.get('registration_end_time'),
                    'campaign_start_time': campaign_data.get('campaign_start_time'),
                    'campaign_end_time': campaign_data.get('campaign_end_time'),
                    'campaign_type': individual_campaign_type,
                    'raw_data': campaign_data,  # Store complete raw data
                    'last_synced_at': timezone.now()
                }
                
                # Remove None values to avoid overwriting existing data with None
                campaign_fields = {k: v for k, v in campaign_fields.items() if v is not None}
                
                # Create or update campaign
                campaign, created = Campaign.objects.update_or_create(
                    campaign_id=campaign_id,
                    defaults=campaign_fields
                )
                
                if created:
                    saved_count += 1
                    logger.info(f"✅ Created new campaign: {campaign.name} ({campaign_id})")
                else:
                    updated_count += 1
                    logger.info(f"🔄 Updated existing campaign: {campaign.name} ({campaign_id})")
                    
            except Exception as e:
                error_msg = f"Error saving campaign at index {i}: {str(e)}"
                logger.error(f"❌ {error_msg}")
                errors.append(error_msg)
                continue
        
        result = {
            "saved_count": saved_count,
            "updated_count": updated_count,
            "skipped_count": skipped_count,
            "total_processed": len(campaigns_data),
            "errors": errors
        }
        
        logger.info(f"💾 Campaign save completed: {saved_count} new, {updated_count} updated, {skipped_count} skipped")
        if errors:
            logger.warning(f"⚠️ {len(errors)} errors occurred during save")
            
        return result
    
    def get_campaigns_by_status(self, status: str) -> List[Campaign]:
        """Get campaigns by status."""
        return Campaign.objects.filter(status=status).order_by('-campaign_start_time')
    
    def get_active_campaigns(self) -> List[Campaign]:
        """Get campaigns that are currently active."""
        from datetime import datetime
        now = datetime.now().timestamp()
        
        return Campaign.objects.filter(
            campaign_start_time__lte=now,
            campaign_end_time__gte=now
        ).order_by('-campaign_start_time')
    
    def get_campaigns_with_open_registration(self) -> List[Campaign]:
        """Get campaigns with open registration."""
        from datetime import datetime
        now = datetime.now().timestamp()
        
        return Campaign.objects.filter(
            registration_start_time__lte=now,
            registration_end_time__gte=now
        ).order_by('registration_end_time')
    
    def get_campaign_by_id(self, campaign_id: str) -> Optional[Campaign]:
        """Get a specific campaign by ID."""
        try:
            return Campaign.objects.get(campaign_id=campaign_id)
        except Campaign.DoesNotExist:
            return None
    
    def get_all_campaigns(self, limit: Optional[int] = None) -> List[Campaign]:
        """Get all campaigns, optionally limited."""
        queryset = Campaign.objects.all().order_by('-campaign_start_time', '-created_at')
        if limit:
            queryset = queryset[:limit]
        return list(queryset)
    
    def delete_old_campaigns(self, days_old: int = 90) -> int:
        """Delete campaigns older than specified days."""
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.now() - timedelta(days=days_old)
        cutoff_timestamp = cutoff_date.timestamp()
        
        old_campaigns = Campaign.objects.filter(
            campaign_end_time__lt=cutoff_timestamp
        )
        
        count = old_campaigns.count()
        if count > 0:
            old_campaigns.delete()
            logger.info(f"🗑️ Deleted {count} campaigns older than {days_old} days")
        
        return count
    
    def get_campaign_stats(self) -> Dict[str, Any]:
        """Get campaign statistics."""
        from django.db.models import Count
        
        total_campaigns = Campaign.objects.count()
        status_counts = Campaign.objects.values('status').annotate(count=Count('status'))
        
        stats = {
            "total_campaigns": total_campaigns,
            "status_breakdown": {item['status']: item['count'] for item in status_counts},
            "last_sync": Campaign.objects.order_by('-last_synced_at').first().last_synced_at if total_campaigns > 0 else None
        }
        
        return stats

    def update_product_counts(self, campaign_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Update product counts for campaigns.

        Args:
            campaign_ids: Optional list of specific campaign IDs to update. If None, updates all campaigns.

        Returns:
            Dictionary with update results
        """
        logger.info(f"🔢 Starting product count update for campaigns")

        if campaign_ids:
            # Update specific campaigns
            campaigns = Campaign.objects.filter(campaign_id__in=campaign_ids)
            logger.info(f"📋 Updating product counts for {len(campaign_ids)} specific campaigns")
        else:
            # Update all campaigns
            campaigns = Campaign.objects.all()
            logger.info(f"📋 Updating product counts for all campaigns")

        updated_count = 0
        errors = []

        for campaign in campaigns:
            try:
                old_count = campaign.product_count
                new_count = campaign.update_product_count()

                if old_count != new_count:
                    logger.info(f"🔄 Updated {campaign.name} ({campaign.campaign_id}): {old_count} → {new_count} products")
                    updated_count += 1
                else:
                    logger.debug(f"✅ {campaign.name} ({campaign.campaign_id}): product count unchanged ({new_count})")

            except Exception as e:
                error_msg = f"Error updating product count for campaign {campaign.campaign_id}: {str(e)}"
                logger.error(f"❌ {error_msg}")
                errors.append(error_msg)
                continue

        result = {
            "campaigns_processed": campaigns.count(),
            "campaigns_updated": updated_count,
            "errors": errors
        }

        logger.info(f"🔢 Product count update completed: {updated_count} campaigns updated")
        if errors:
            logger.warning(f"⚠️ {len(errors)} errors occurred during update")

        return result
