"""
Creator Metrics Service - Updates per-creator metrics from showcase updates
"""

from decimal import Decimal
from typing import Dict, List, Any
from datetime import datetime, timedelta
from django.db.models import Count, Sum, Q
from django.utils import timezone
from core.logger import logger
from tiktok.models import TTCreator, ShowcaseUpdate


class CreatorMetricsService:
    """Service to calculate and update per-creator metrics"""
    
    def __init__(self):
        self.stats = {
            'creators_updated': 0,
            'total_products_substituted': 0,
            'total_gmv_generated': Decimal('0.00'),
            'errors': []
        }
    
    def update_all_creator_metrics(self, days_back: int = None) -> Dict[str, Any]:
        """
        Update metrics for all creators based on their showcase updates.
        
        Args:
            days_back: Number of days to look back (None = all time)
            
        Returns:
            Dict with update statistics
        """
        logger.info("🚀 Starting creator metrics update...")
        
        # Get all creators
        creators = TTCreator.objects.all()
        
        for creator in creators:
            try:
                self.update_creator_metrics(creator, days_back)
                self.stats['creators_updated'] += 1
                
            except Exception as e:
                error_msg = f"Failed to update metrics for creator {creator.username}: {e}"
                logger.error(error_msg)
                self.stats['errors'].append(error_msg)
        
        logger.info(f"✅ Creator metrics update completed: {self.stats}")
        return self.stats
    
    def update_creator_metrics(self, creator: TTCreator, days_back: int = None):
        """
        Update metrics for a specific creator.

        Args:
            creator: TTCreator instance
            days_back: Number of days to look back (None = all time)
        """
        # Build query for showcase updates - match by both discord_id and username
        query = Q()

        # Try to match by discord_id (stored as string in ShowcaseUpdate)
        if creator.discord_id and creator.discord_id.id:
            query |= Q(discord_id=str(creator.discord_id.id))

        # Also try to match by creator username
        if creator.username:
            query |= Q(creator=creator.username)

        # If no matching criteria, skip this creator
        if not query:
            logger.warning(f"No matching criteria for creator {creator.id} - skipping")
            return

        # Add date filter if specified
        if days_back:
            cutoff_date = timezone.now() - timedelta(days=days_back)
            query &= Q(replacement_started_at__gte=cutoff_date)

        # Only count successful updates
        query &= Q(replacement_status='COMPLETED', remove_api_success=True, add_api_success=True)
        
        # Get showcase updates for this creator
        showcase_updates = ShowcaseUpdate.objects.filter(query)
        
        # Calculate products substituted
        products_substituted = showcase_updates.count()
        
        # Calculate GMV generated
        gmv_generated = self.calculate_gmv_from_updates(showcase_updates)
        
        # Update creator metrics
        creator.products_substituted = products_substituted
        creator.gmv_generated = gmv_generated
        creator.metrics_last_updated = timezone.now()
        creator.save(update_fields=['products_substituted', 'gmv_generated', 'metrics_last_updated'])
        
        # Update stats
        self.stats['total_products_substituted'] += products_substituted
        self.stats['total_gmv_generated'] += gmv_generated
        
        logger.info(f"📊 Updated metrics for {creator.username}: "
                   f"Products: {products_substituted}, GMV: ${gmv_generated}")
    
    def calculate_gmv_from_updates(self, showcase_updates) -> Decimal:
        """
        Calculate GMV from showcase updates.

        Args:
            showcase_updates: QuerySet of ShowcaseUpdate objects

        Returns:
            Decimal: Total GMV generated
        """
        total_gmv = Decimal('0.00')

        for update in showcase_updates:
            if update.lowest_price_formatted:
                try:
                    # Extract price from formatted string (e.g., "$19.99" or "USD 25.18" -> 19.99)
                    price_str = str(update.lowest_price_formatted).strip()

                    # Remove common currency symbols and prefixes
                    price_str = price_str.replace('$', '').replace('€', '').replace('£', '')
                    price_str = price_str.replace('USD', '').replace('EUR', '').replace('GBP', '')
                    price_str = price_str.replace('CAD', '').replace('AUD', '').replace('JPY', '')
                    price_str = price_str.replace(',', '').replace(' ', '').strip()

                    # Handle empty strings after cleaning
                    if not price_str:
                        logger.warning(f"Empty price string after cleaning for update {update.id}")
                        continue

                    # Try to convert to Decimal
                    price = Decimal(price_str)

                    # Sanity check - price should be positive and reasonable
                    if price < 0 or price > 10000:  # Assuming max product price of $10,000
                        logger.warning(f"Suspicious price value {price} for update {update.id}")
                        continue

                    total_gmv += price

                except (ValueError, TypeError, Exception) as e:
                    logger.warning(f"Could not parse price '{update.lowest_price_formatted}' "
                                 f"for update {update.id}: {e}")
                    continue

        return total_gmv
    
    def get_creator_metrics_summary(self) -> List[Dict[str, Any]]:
        """
        Get summary of all creator metrics.
        
        Returns:
            List of creator metrics dictionaries
        """
        creators = TTCreator.objects.filter(
            products_substituted__gt=0
        ).order_by('-gmv_generated')
        
        summary = []
        for creator in creators:
            summary.append({
                'creator_id': creator.id,
                'username': creator.username,
                'discord_username': creator.discord_username,
                'products_substituted': creator.products_substituted,
                'gmv_generated': float(creator.gmv_generated),
                'metrics_last_updated': creator.metrics_last_updated.isoformat() if creator.metrics_last_updated else None,
                'avg_gmv_per_product': float(creator.gmv_generated / creator.products_substituted) if creator.products_substituted > 0 else 0
            })
        
        return summary
    
    def get_creator_metrics_by_discord_id(self, discord_id: str) -> Dict[str, Any]:
        """
        Get metrics for a specific creator by Discord ID.
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            Dict with creator metrics or None if not found
        """
        try:
            creator = TTCreator.objects.get(discord_id__id=discord_id)
            
            return {
                'creator_id': creator.id,
                'username': creator.username,
                'discord_username': creator.discord_username,
                'discord_id': discord_id,
                'products_substituted': creator.products_substituted,
                'gmv_generated': float(creator.gmv_generated),
                'metrics_last_updated': creator.metrics_last_updated.isoformat() if creator.metrics_last_updated else None,
                'avg_gmv_per_product': float(creator.gmv_generated / creator.products_substituted) if creator.products_substituted > 0 else 0
            }
            
        except TTCreator.DoesNotExist:
            return None
    
    def update_metrics_for_recent_updates(self, hours: int = 24):
        """
        Update metrics only for creators who had showcase updates in the last N hours.
        This is more efficient for daily cron jobs.

        Args:
            hours: Number of hours to look back for recent updates
        """
        logger.info(f"🔄 Updating metrics for creators with updates in last {hours} hours...")

        # Find creators who had updates in the specified time period
        cutoff_time = timezone.now() - timedelta(hours=hours)

        # Get both discord_ids and creator usernames from recent updates
        recent_updates = ShowcaseUpdate.objects.filter(
            replacement_started_at__gte=cutoff_time,
            replacement_status='COMPLETED'
        ).values('discord_id', 'creator').distinct()

        logger.info(f"📋 Found {len(recent_updates)} unique creator identifiers with recent updates")

        # Track creators we've already updated to avoid duplicates
        updated_creator_ids = set()

        # Update metrics for these creators
        for update_info in recent_updates:
            discord_id = update_info['discord_id']
            creator_username = update_info['creator']

            try:
                # Try to find creator by discord_id first
                creator = None
                if discord_id:
                    try:
                        creator = TTCreator.objects.get(discord_id__id=discord_id)
                    except TTCreator.DoesNotExist:
                        pass

                # If not found by discord_id, try by username
                if not creator and creator_username:
                    try:
                        creator = TTCreator.objects.get(username=creator_username)
                    except TTCreator.DoesNotExist:
                        pass

                if creator and creator.id not in updated_creator_ids:
                    self.update_creator_metrics(creator)
                    self.stats['creators_updated'] += 1
                    updated_creator_ids.add(creator.id)
                    logger.info(f"✅ Updated metrics for creator: {creator.username} (ID: {creator.id})")
                elif not creator:
                    logger.warning(f"Creator not found for discord_id: {discord_id}, username: {creator_username}")

            except Exception as e:
                error_msg = f"Failed to update metrics for discord_id {discord_id}, username {creator_username}: {e}"
                logger.error(error_msg)
                self.stats['errors'].append(error_msg)

        logger.info(f"✅ Recent metrics update completed: {self.stats}")
        return self.stats
