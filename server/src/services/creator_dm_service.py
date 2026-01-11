"""
Creator Discord DM Service
Sends personalized Discord DMs to creators about their showcase updates, metrics, and other notifications.
"""

from decimal import Decimal
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Count, Sum, Q
from core.logger import logger
from services.discord_notifications import DiscordNotificationService


class CreatorDMService:
    """Service for sending personalized Discord DMs to creators."""
    
    def __init__(self):
        self.discord_service = DiscordNotificationService()
    
    def send_daily_showcase_updates_to_creators(self, hours_back: int = 24) -> Dict[str, Any]:
        """
        Send individual DMs to creators for each showcase update from the last N hours.
        Each product update gets its own embed with product details and image.

        Args:
            hours_back: Number of hours to look back for updates (default: 24)

        Returns:
            Dict with results and statistics
        """
        from tiktok.models import ShowcaseUpdate
        import uuid

        logger.info(f"🚀 Sending individual showcase update DMs to creators (last {hours_back} hours)")

        # Generate batch ID for this run
        batch_id = f"showcase_dm_{timezone.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        logger.info(f"📋 Batch ID: {batch_id}")

        # Get showcase updates from the last N hours
        cutoff_time = timezone.now() - timedelta(hours=hours_back)
        # ✅ FIXED: Use same success criteria as metrics service
        recent_updates = ShowcaseUpdate.objects.filter(
            replacement_completed_at__gte=cutoff_time,
            replacement_status='COMPLETED',    # Only completed replacements
            remove_api_success=True,           # Only successful API removals
            add_api_success=True               # Only successful API additions
        ).select_related('affiliate_link_record').order_by('creator', '-replacement_completed_at')

        if not recent_updates.exists():
            logger.info("📭 No recent showcase updates found - no DMs to send")
            return {
                'success': True,
                'creators_messaged': 0,
                'total_updates': 0,
                'dms_sent': 0,
                'dms_queued': 0,
                'dms_failed': 0,
                'batch_id': batch_id
            }

        logger.info(f"📊 Found {recent_updates.count()} updates to send as individual DMs")

        # Send individual DM for each update
        results = {
            'success': True,
            'creators_messaged': 0,
            'total_updates': recent_updates.count(),
            'dms_sent': 0,
            'dms_queued': 0,
            'dms_failed': 0,
            'creator_details': [],
            'update_details': [],  # Track individual update results
            'batch_id': batch_id
        }

        creators_messaged = set()  # Track unique creators

        for showcase_update in recent_updates:
            try:
                logger.debug(f"🔍 Processing update: {showcase_update.product_name[:30]}... for {showcase_update.creator}")

                # Create individual product embed
                embed = self._create_individual_product_embed(showcase_update)

                # Send DM with logging context for persistent tracking
                success = self.discord_service.send_dm_to_user(
                    discord_id=showcase_update.discord_id,
                    embed=embed,
                    creator=showcase_update.creator,
                    showcase_update=showcase_update,
                    triggered_by='cron_job',
                    batch_id=batch_id
                )

                if success:
                    results['dms_sent'] += 1
                    logger.info(f"✅ Individual product DM sent to {showcase_update.creator} for {showcase_update.product_name[:30]}...")
                else:
                    results['dms_queued'] += 1
                    logger.info(f"⏳ Individual product DM queued for {showcase_update.creator} (rate limited)")

                # Track creators messaged
                creators_messaged.add(showcase_update.creator)

                # Track individual update results
                results['update_details'].append({
                    'creator': showcase_update.creator,
                    'discord_id': showcase_update.discord_id,
                    'product_name': showcase_update.product_name,
                    'commission_improvement': showcase_update.commission_improvement,
                    'status': 'sent' if success else 'queued'
                })

            except Exception as e:
                results['dms_failed'] += 1
                logger.error(f"❌ Failed to send individual product DM to {showcase_update.creator}: {e}")

                # Track creators messaged even if failed
                creators_messaged.add(showcase_update.creator)

                # Track failed update
                results['update_details'].append({
                    'creator': showcase_update.creator,
                    'discord_id': showcase_update.discord_id,
                    'product_name': showcase_update.product_name,
                    'commission_improvement': showcase_update.commission_improvement,
                    'status': 'failed',
                    'error': str(e)
                })

        # Set final creator count
        results['creators_messaged'] = len(creators_messaged)

        # Create summary by creator for reporting
        creator_summary = {}
        for detail in results['update_details']:
            creator = detail['creator']
            if creator not in creator_summary:
                creator_summary[creator] = {
                    'creator': creator,
                    'discord_id': detail['discord_id'],
                    'updates_count': 0,
                    'sent_count': 0,
                    'queued_count': 0,
                    'failed_count': 0
                }

            creator_summary[creator]['updates_count'] += 1
            if detail['status'] == 'sent':
                creator_summary[creator]['sent_count'] += 1
            elif detail['status'] == 'queued':
                creator_summary[creator]['queued_count'] += 1
            elif detail['status'] == 'failed':
                creator_summary[creator]['failed_count'] += 1

        results['creator_details'] = list(creator_summary.values())

        logger.info(f"📤 Individual showcase update DMs completed: {results['dms_sent']} sent, {results['dms_queued']} queued, {results['dms_failed']} failed")
        logger.info(f"👥 {results['creators_messaged']} unique creators received DMs")
        return results
    
    def get_discord_username(self, discord_id: str) -> str:
        """Get Discord username from Discord ID (placeholder implementation)."""
        # This would typically make a Discord API call to get the username
        # For now, return None to use the fallback logic
        return None

    def _create_individual_product_embed(self, showcase_update) -> Dict[str, Any]:
        """Create an individual product embed for a showcase update."""

        # Get creator username, fallback to Discord username if needed
        creator_username = showcase_update.creator if showcase_update.creator else None

        # Fallback to Discord username if creator username not available
        if not creator_username:
            creator_username = self.get_discord_username(showcase_update.discord_id)

        # Calculate commission rates as percentages
        old_commission_pct = (showcase_update.old_commission_rate or 0) / 100
        new_commission_pct = (showcase_update.new_commission_rate or 0) / 100
        improvement_pct = (showcase_update.commission_improvement or 0) / 100

        # Show creator username instead of Discord ID
        user_display = creator_username if creator_username else showcase_update.discord_id

        # Create compact embed message with thumbnail
        embed = {
            "title": f"🎉 Showcase Updated!",
            "description": f"**{showcase_update.product_name}** • {showcase_update.shop_name}\n📊 **{old_commission_pct:.2f}%** → **{new_commission_pct:.2f}%** (+{improvement_pct:.2f}%)",
            "color": 0x00ff00,
            "fields": [
                {
                    "name": "🕐 Updated",
                    "value": f"<t:{int(showcase_update.replacement_completed_at.timestamp())}:R>",
                    "inline": True
                },
                {
                    "name": "💰 Commission Boost",
                    "value": f"+{improvement_pct:.2f}%",
                    "inline": True
                }
            ],
            "timestamp": timezone.now().isoformat()
        }

        # Add product image if available
        if hasattr(showcase_update, 'product_image_url') and showcase_update.product_image_url:
            embed["thumbnail"] = {
                "url": showcase_update.product_image_url
            }
        elif hasattr(showcase_update, 'affiliate_link_record') and showcase_update.affiliate_link_record:
            # Try to get image from affiliate link record
            if hasattr(showcase_update.affiliate_link_record, 'product_image_url') and showcase_update.affiliate_link_record.product_image_url:
                embed["thumbnail"] = {
                    "url": showcase_update.affiliate_link_record.product_image_url
                }

        return embed

    def send_weekly_report_to_creators(self) -> Dict[str, Any]:
        """
        Send weekly report DMs to all creators every Sunday.
        Includes:
        - Weekly total showcase update count
        - Weekly GMV generated

        Returns:
            Dict with results and statistics
        """
        from tiktok.models import ShowcaseUpdate, TTCreator
        import uuid

        logger.info("📊 Sending weekly report DMs to creators")

        # Generate batch ID for this run
        batch_id = f"weekly_report_{timezone.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        logger.info(f"📋 Batch ID: {batch_id}")

        # Calculate date range for the past week (7 days)
        end_date = timezone.now()
        start_date = end_date - timedelta(days=7)

        results = {
            'success': True,
            'creators_messaged': 0,
            'dms_sent': 0,
            'dms_queued': 0,
            'dms_failed': 0,
            'creator_details': [],
            'batch_id': batch_id,
            'week_start': start_date.isoformat(),
            'week_end': end_date.isoformat()
        }

        # Get all creators with discord_id
        creators = TTCreator.objects.filter(
            discord_id__isnull=False
        ).select_related('discord_id')

        logger.info(f"👥 Found {creators.count()} creators to send weekly reports")

        for creator in creators:
            try:
                discord_id = creator.discord_id.discord_id if creator.discord_id else None

                if not discord_id or discord_id.startswith('pending_'):
                    logger.debug(f"⏭️ Skipping creator {creator.username} - no valid discord_id")
                    continue

                # Get weekly stats for this creator
                weekly_stats = self._get_creator_weekly_stats(creator, start_date, end_date)

                # Skip creators with no activity
                if weekly_stats['update_count'] == 0:
                    logger.debug(f"⏭️ Skipping creator {creator.username} - no weekly activity")
                    continue

                # Create weekly report embed
                embed = self._create_weekly_report_embed(creator, weekly_stats, start_date, end_date)

                # Send DM
                success = self.discord_service.send_dm_to_user(
                    discord_id=discord_id,
                    embed=embed,
                    creator=creator.username,
                    triggered_by='weekly_report',
                    batch_id=batch_id
                )

                if success:
                    results['dms_sent'] += 1
                    logger.info(f"✅ Weekly report sent to {creator.username}")
                else:
                    results['dms_queued'] += 1
                    logger.info(f"⏳ Weekly report queued for {creator.username} (rate limited)")

                results['creators_messaged'] += 1
                results['creator_details'].append({
                    'creator': creator.username,
                    'discord_id': discord_id,
                    'update_count': weekly_stats['update_count'],
                    'gmv': float(weekly_stats['gmv']),
                    'status': 'sent' if success else 'queued'
                })

            except Exception as e:
                results['dms_failed'] += 1
                logger.error(f"❌ Failed to send weekly report to {creator.username}: {e}")
                results['creator_details'].append({
                    'creator': creator.username,
                    'status': 'failed',
                    'error': str(e)
                })

        logger.info(f"📤 Weekly reports completed: {results['dms_sent']} sent, {results['dms_queued']} queued, {results['dms_failed']} failed")
        return results

    def _get_creator_weekly_stats(self, creator, start_date, end_date) -> Dict[str, Any]:
        """Get weekly statistics for a specific creator."""
        from tiktok.models import ShowcaseUpdate
        from services.creator_metrics_service import CreatorMetricsService

        # Build query to match creator by both discord_id and username
        query = Q()

        if creator.discord_id and creator.discord_id.discord_id:
            query |= Q(discord_id=str(creator.discord_id.discord_id))

        if creator.username:
            query |= Q(creator=creator.username)

        if not query:
            return {'update_count': 0, 'gmv': Decimal('0.00')}

        # Get successful updates from this week
        weekly_updates = ShowcaseUpdate.objects.filter(
            query,
            replacement_completed_at__gte=start_date,
            replacement_completed_at__lt=end_date,
            replacement_status='COMPLETED',
            remove_api_success=True,
            add_api_success=True
        )

        update_count = weekly_updates.count()

        # Calculate GMV
        metrics_service = CreatorMetricsService()
        gmv = metrics_service.calculate_gmv_from_updates(weekly_updates)

        return {
            'update_count': update_count,
            'gmv': gmv
        }

    def _create_weekly_report_embed(self, creator, weekly_stats, start_date, end_date) -> Dict[str, Any]:
        """Create embed for weekly report."""

        update_count = weekly_stats['update_count']
        gmv = weekly_stats['gmv']

        # Format dates for display
        week_start_str = start_date.strftime('%b %d')
        week_end_str = end_date.strftime('%b %d, %Y')

        # Determine emoji based on performance
        if update_count >= 10:
            performance_emoji = "🔥"
            performance_text = "Outstanding week!"
        elif update_count >= 5:
            performance_emoji = "⭐"
            performance_text = "Great progress!"
        elif update_count >= 1:
            performance_emoji = "✨"
            performance_text = "Keep it up!"
        else:
            performance_emoji = "📊"
            performance_text = "Let's boost those numbers!"

        embed = {
            "title": f"📈 Weekly Report ({week_start_str} - {week_end_str})",
            "description": f"{performance_emoji} **{performance_text}**\n\nHere's your weekly showcase optimization summary:",
            "color": 0x5865F2,  # Discord blurple
            "fields": [
                {
                    "name": "🔄 Products Optimized",
                    "value": f"**{update_count}** upgraded to higher commission",
                    "inline": True
                },
                {
                    "name": "💰 GMV from Optimized Products",
                    "value": f"**${gmv:,.2f}**",
                    "inline": True
                }
            ],
            "footer": {
                "text": "MomentIQ • Weekly Optimization Report"
            },
            "timestamp": timezone.now().isoformat()
        }

        # Add comparison or encouragement based on performance
        if update_count > 0:
            avg_gmv_per_product = gmv / update_count if update_count > 0 else Decimal('0')
            embed["fields"].append({
                "name": "📊 Avg GMV per Optimized Product",
                "value": f"**${avg_gmv_per_product:,.2f}**",
                "inline": True
            })

        return embed
