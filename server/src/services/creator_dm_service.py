"""
Creator Discord DM Service
Sends personalized Discord DMs to creators about their showcase updates, metrics, and other notifications.
"""

from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from django.utils import timezone
from core.logger import logger
from services.discord_notifications import DiscordNotificationService


class CreatorDMService:
    """Service for sending personalized Discord DMs to creators."""
    
    def __init__(self):
        self.discord_service = DiscordNotificationService()
    
    def send_daily_showcase_updates_to_creators(self, hours_back: int = 24) -> Dict[str, Any]:
        """
        Send daily summary DMs to creators about their showcase updates from the last N hours.
        
        Args:
            hours_back: Number of hours to look back for updates (default: 24)
            
        Returns:
            Dict with results and statistics
        """
        from tiktok.models import ShowcaseUpdate
        
        logger.info(f"🚀 Sending daily showcase update DMs to creators (last {hours_back} hours)")
        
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
                'dms_failed': 0
            }
        
        # Group updates by creator
        updates_by_creator = {}
        for update in recent_updates:
            creator_key = f"{update.creator}_{update.discord_id}"
            if creator_key not in updates_by_creator:
                updates_by_creator[creator_key] = {
                    'creator': update.creator,
                    'discord_id': update.discord_id,
                    'updates': []
                }
            updates_by_creator[creator_key]['updates'].append(update)

        logger.info(f"📊 Found {recent_updates.count()} updates for {len(updates_by_creator)} creators")

        # Debug: Log the structure of updates_by_creator
        logger.debug(f"🔍 updates_by_creator keys: {list(updates_by_creator.keys())}")
        for key, value in updates_by_creator.items():
            logger.debug(f"🔍 {key}: type={type(value)}, keys={value.keys() if isinstance(value, dict) else 'not dict'}")
        
        # Send DMs to each creator
        results = {
            'success': True,
            'creators_messaged': 0,
            'total_updates': recent_updates.count(),
            'dms_sent': 0,
            'dms_queued': 0,
            'dms_failed': 0,
            'creator_details': []
        }
        
        # Debug: Log what we're about to iterate over
        logger.debug(f"🔍 About to iterate over {len(updates_by_creator)} creators")
        logger.debug(f"🔍 updates_by_creator.values() type: {type(updates_by_creator.values())}")

        for i, creator_data in enumerate(updates_by_creator.values()):
            logger.debug(f"🔍 Processing creator {i+1}: type={type(creator_data)}, value={creator_data}")

            try:
                # Debug: Check if creator_data is actually a dictionary
                if not isinstance(creator_data, dict):
                    logger.error(f"❌ creator_data is not a dict, it's {type(creator_data)}: {creator_data}")
                    results['dms_failed'] += 1
                    continue

                # Validate required keys
                if 'creator' not in creator_data or 'discord_id' not in creator_data or 'updates' not in creator_data:
                    logger.error(f"❌ creator_data missing required keys: {creator_data.keys()}")
                    results['dms_failed'] += 1
                    continue

                embed = self._create_daily_summary_embed(creator_data)
                success = self.discord_service.send_dm_to_user(creator_data['discord_id'], embed)

                if success:
                    results['dms_sent'] += 1
                    logger.info(f"✅ Daily summary DM sent to {creator_data['creator']} ({len(creator_data['updates'])} updates)")
                else:
                    results['dms_queued'] += 1
                    logger.info(f"⏳ Daily summary DM queued for {creator_data['creator']} (rate limited)")

                results['creators_messaged'] += 1
                results['creator_details'].append({
                    'creator': creator_data['creator'],
                    'discord_id': creator_data['discord_id'],
                    'updates_count': len(creator_data['updates']),
                    'status': 'sent' if success else 'queued'
                })

            except Exception as e:
                results['dms_failed'] += 1
                # Safe error logging - handle case where creator_data might not be a dict
                try:
                    creator_name = creator_data.get('creator', str(creator_data)) if isinstance(creator_data, dict) else str(creator_data)
                except:
                    creator_name = f"unknown_creator_{type(creator_data)}"
                logger.error(f"❌ Failed to send daily summary DM to {creator_name}: {e}")
                logger.error(f"🔍 Debug - creator_data type: {type(creator_data)}, value: {creator_data}")

                # Safe error details - only add if creator_data is a dict
                if isinstance(creator_data, dict) and all(key in creator_data for key in ['creator', 'discord_id', 'updates']):
                    results['creator_details'].append({
                        'creator': creator_data['creator'],
                        'discord_id': creator_data['discord_id'],
                        'updates_count': len(creator_data['updates']),
                        'status': 'failed',
                        'error': str(e)
                    })
                else:
                    results['creator_details'].append({
                        'creator': str(creator_data),
                        'discord_id': 'unknown',
                        'updates_count': 0,
                        'status': 'failed',
                        'error': f"Invalid creator_data structure: {e}"
                    })
        
        logger.info(f"📤 Daily showcase update DMs completed: {results['dms_sent']} sent, {results['dms_queued']} queued, {results['dms_failed']} failed")
        return results
    
    def _create_daily_summary_embed(self, creator_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a daily summary embed for a creator's showcase updates."""
        updates = creator_data['updates']
        creator = creator_data['creator']

        # Calculate totals - handle None values safely
        total_updates = len(updates)
        total_commission_improvement = sum(
            float(update.commission_improvement or 0) for update in updates
        )
        avg_improvement = total_commission_improvement / total_updates if total_updates > 0 else 0
        
        # Create embed
        embed = {
            "title": f"📊 Daily Showcase Report • {creator}",
            "description": f"Your showcase was automatically optimized with **{total_updates}** product upgrade{'s' if total_updates != 1 else ''}!",
            "color": 0x00ff00,  # Green
            "fields": [
                {
                    "name": "🚀 Commission Improvements",
                    "value": f"**+{total_commission_improvement/100:.2f}%** total improvement\n**+{avg_improvement/100:.2f}%** average per product",
                    "inline": True
                },
                {
                    "name": "💰 Earning Potential",
                    "value": f"Higher commissions = More money per sale! 💸",
                    "inline": True
                }
            ],
            "footer": {
                "text": f"Automatic optimization • {total_updates} product{'s' if total_updates != 1 else ''} upgraded"
            },
            "timestamp": timezone.now().isoformat()
        }
        
        # Add top updates (max 3) - handle None values safely
        if updates:
            top_updates = sorted(
                updates,
                key=lambda x: float(x.commission_improvement or 0),
                reverse=True
            )[:3]
            update_list = []

            for i, update in enumerate(top_updates, 1):
                # Safely handle None values in commission rates
                old_rate = float(update.old_commission_rate or 0)
                new_rate = float(update.new_commission_rate or 0)
                improvement = float(update.commission_improvement or 0)

                update_list.append(
                    f"**{i}.** {update.product_name[:40]}{'...' if len(update.product_name) > 40 else ''}\n"
                    f"   📊 {old_rate/100:.2f}% → {new_rate/100:.2f}% "
                    f"(+{improvement/100:.2f}%)"
                )
            
            embed["fields"].append({
                "name": f"🏆 Top Product Upgrades",
                "value": "\n\n".join(update_list),
                "inline": False
            })
        
        return embed

    def send_new_sample_applications_to_creators(self, hours_back: int = 24) -> Dict[str, Any]:
        """
        Send DMs to creators about their new sample applications from the last N hours.

        Args:
            hours_back: Number of hours to look back for new applications (default: 24)

        Returns:
            Dict with results and statistics
        """
        from tiktok.models import NewSampleApplication

        logger.info(f"🚀 Sending new sample application DMs to creators (last {hours_back} hours)")

        # Get new sample applications from the last N hours
        cutoff_time = timezone.now() - timedelta(hours=hours_back)
        new_applications = NewSampleApplication.objects.filter(
            created_at__gte=cutoff_time
        ).order_by('creator', '-created_at')

        if not new_applications.exists():
            logger.info("📭 No new sample applications found - no DMs to send")
            return {
                'success': True,
                'creators_messaged': 0,
                'total_applications': 0,
                'dms_sent': 0,
                'dms_queued': 0,
                'dms_failed': 0
            }

        # Group applications by creator
        apps_by_creator = {}
        for app in new_applications:
            creator_key = f"{app.creator}_{app.discord_id}"
            if creator_key not in apps_by_creator:
                apps_by_creator[creator_key] = {
                    'creator': app.creator,
                    'discord_id': app.discord_id,
                    'applications': []
                }
            apps_by_creator[creator_key]['applications'].append(app)

        logger.info(f"📊 Found {new_applications.count()} new applications for {len(apps_by_creator)} creators")

        # Send DMs to each creator
        results = {
            'success': True,
            'creators_messaged': 0,
            'total_applications': new_applications.count(),
            'dms_sent': 0,
            'dms_queued': 0,
            'dms_failed': 0,
            'creator_details': []
        }

        for creator_data in apps_by_creator.values():
            try:
                embed = self._create_sample_applications_embed(creator_data)
                success = self.discord_service.send_dm_to_user(creator_data['discord_id'], embed)

                if success:
                    results['dms_sent'] += 1
                    logger.info(f"✅ Sample applications DM sent to {creator_data['creator']} ({len(creator_data['applications'])} new apps)")
                else:
                    results['dms_queued'] += 1
                    logger.info(f"⏳ Sample applications DM queued for {creator_data['creator']} (rate limited)")

                results['creators_messaged'] += 1
                results['creator_details'].append({
                    'creator': creator_data['creator'],
                    'discord_id': creator_data['discord_id'],
                    'applications_count': len(creator_data['applications']),
                    'status': 'sent' if success else 'queued'
                })

            except Exception as e:
                results['dms_failed'] += 1
                logger.error(f"❌ Failed to send sample applications DM to {creator_data['creator']}: {e}")
                results['creator_details'].append({
                    'creator': creator_data['creator'],
                    'discord_id': creator_data['discord_id'],
                    'applications_count': len(creator_data['applications']),
                    'status': 'failed',
                    'error': str(e)
                })

        logger.info(f"📤 Sample applications DMs completed: {results['dms_sent']} sent, {results['dms_queued']} queued, {results['dms_failed']} failed")
        return results

    def _create_sample_applications_embed(self, creator_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create an embed for a creator's new sample applications."""
        applications = creator_data['applications']
        creator = creator_data['creator']

        total_apps = len(applications)

        # Create embed
        embed = {
            "title": f"📦 New Sample Applications • {creator}",
            "description": f"You have **{total_apps}** new sample application{'s' if total_apps != 1 else ''} ready for processing!",
            "color": 0x0099ff,  # Blue
            "fields": [
                {
                    "name": "🎯 Status",
                    "value": f"**{total_apps}** new application{'s' if total_apps != 1 else ''} detected",
                    "inline": True
                },
                {
                    "name": "⚡ Next Steps",
                    "value": "Applications are being processed automatically",
                    "inline": True
                }
            ],
            "footer": {
                "text": f"Sample applications • {total_apps} new item{'s' if total_apps != 1 else ''}"
            },
            "timestamp": timezone.now().isoformat()
        }

        # Add sample applications list (max 5)
        if applications:
            app_list = []
            for i, app in enumerate(applications[:5], 1):
                app_list.append(
                    f"**{i}.** {app.product_name[:50]}{'...' if len(app.product_name) > 50 else ''}\n"
                    f"   📍 {app.shop_name}\n"
                    f"   🆔 `{app.sample_product_id}`"
                )

            if len(applications) > 5:
                app_list.append(f"... and {len(applications) - 5} more")

            embed["fields"].append({
                "name": f"📋 New Sample Applications",
                "value": "\n\n".join(app_list),
                "inline": False
            })

        return embed
