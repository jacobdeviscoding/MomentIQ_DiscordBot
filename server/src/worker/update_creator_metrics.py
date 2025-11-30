"""
Celery task for updating creator metrics
"""

from celery import shared_task
from core.logger import logger
from services.creator_metrics_service import CreatorMetricsService
from services.discord_notifications import DiscordNotificationService
from datetime import datetime


@shared_task(bind=True, name="default:update_creator_metrics")
def update_creator_metrics(self):
    """
    Celery task to update creator metrics daily.
    This runs after showcase updates to calculate per-creator GMV and product counts.
    """
    logger.info("🚀 Starting creator metrics update task")
    
    try:
        # Initialize metrics service
        metrics_service = CreatorMetricsService()
        
        # Update metrics for creators who had updates in the last 25 hours
        # (25 hours to account for any timing differences with showcase updates)
        results = metrics_service.update_metrics_for_recent_updates(hours=25)
        
        logger.info(f"✅ Creator metrics update task completed:")
        logger.info(f"   Creators updated: {results['creators_updated']}")
        logger.info(f"   Total products substituted: {results['total_products_substituted']}")
        logger.info(f"   Total GMV generated: ${results['total_gmv_generated']}")
        
        if results['errors']:
            logger.warning(f"   Errors encountered: {len(results['errors'])}")
            for error in results['errors']:
                logger.error(f"   - {error}")
        
        # Send Discord notification about the update
        send_metrics_update_notification(results)
        
        # Return results for Celery monitoring
        return {
            'success': True,
            'creators_updated': results['creators_updated'],
            'total_products_substituted': results['total_products_substituted'],
            'total_gmv_generated': float(results['total_gmv_generated']),
            'errors_count': len(results['errors'])
        }
        
    except Exception as e:
        logger.error(f"❌ Creator metrics update task failed: {e}")
        
        # Send error notification
        send_error_notification(str(e))
        
        # Re-raise for Celery to mark as failed
        raise self.retry(exc=e, countdown=300, max_retries=3)  # Retry after 5 minutes, max 3 times


def send_metrics_update_notification(results):
    """
    Send Discord notification about metrics update completion.

    Note: Creator DMs are sent in real-time by sample_product_matching.py
    when showcase products are replaced. This function only sends admin notification.
    """
    try:
        # Get DM stats from database (DMs sent in real-time during replacements)
        from tiktok.models import DMLog
        from django.utils import timezone
        from datetime import timedelta

        cutoff = timezone.now() - timedelta(hours=25)
        dm_logs = DMLog.objects.filter(created_at__gte=cutoff, dm_type='SHOWCASE_UPDATE')
        dm_stats = {
            'sent': dm_logs.filter(status='SENT').count(),
            'queued': dm_logs.filter(status='QUEUED').count(),
            'failed': dm_logs.filter(status='FAILED').count(),
        }
        creators_messaged = dm_logs.values('discord_id').distinct().count()

        logger.info(f"📊 DM stats from DB: {dm_stats['sent']} sent, {dm_stats['queued']} queued, {dm_stats['failed']} failed")

        # Send admin notification to channel
        discord_service = DiscordNotificationService()

        embed = {
            "title": "📊 Creator Metrics Update Completed",
            "description": f"Daily creator metrics updated. Creator DMs sent in real-time.",
            "color": 0x00ff00,  # Green
            "fields": [
                {
                    "name": "👥 Creators Updated",
                    "value": str(results['creators_updated']),
                    "inline": True
                },
                {
                    "name": "📦 Products Substituted",
                    "value": str(results['total_products_substituted']),
                    "inline": True
                },
                {
                    "name": "💰 GMV Generated",
                    "value": f"${results['total_gmv_generated']:.2f}",
                    "inline": True
                },
                {
                    "name": "📤 Creator DMs (Last 25h)",
                    "value": f"**{dm_stats['sent']}** sent\n**{dm_stats['queued']}** queued\n**{dm_stats['failed']}** failed",
                    "inline": True
                },
                {
                    "name": "🎯 Creators Messaged",
                    "value": f"{creators_messaged} creators",
                    "inline": True
                },
                {
                    "name": "🕐 Updated At",
                    "value": f"<t:{int(datetime.now().timestamp())}:F>",
                    "inline": False
                }
            ]
        }

        if results['errors']:
            embed["fields"].append({
                "name": "⚠️ Errors",
                "value": f"{len(results['errors'])} errors encountered",
                "inline": True
            })
            embed["color"] = 0xffaa00  # Orange for warnings

        success = discord_service.send_embed_to_channel(embed)

        if success:
            logger.info("📤 Sent Discord admin notification about metrics update")
        else:
            logger.warning("⚠️ Failed to send Discord admin notification")

    except Exception as e:
        logger.error(f"Error sending metrics notification: {e}")


def send_error_notification(error_message):
    """
    Send Discord notification about metrics update error
    """
    try:
        discord_service = DiscordNotificationService()
        
        embed = {
            "title": "❌ Creator Metrics Update Failed",
            "description": "Daily creator metrics update encountered an error",
            "color": 0xff0000,  # Red
            "fields": [
                {
                    "name": "Error Message",
                "value": error_message[:1000],  # Truncate if too long
                    "inline": False
                },
                {
                    "name": "🕐 Failed At",
                    "value": f"<t:{int(datetime.now().timestamp())}:F>",
                    "inline": False
                }
            ]
        }
        
        discord_service.send_embed_to_channel(embed)
        logger.info("📤 Sent Discord error notification")
        
    except Exception as e:
        logger.error(f"Error sending error notification: {e}")


@shared_task(bind=True, name="default:update_creator_metrics_full")
def update_creator_metrics_full(self):
    """
    Celery task for weekly full creator metrics recalculation.
    This recalculates all metrics from scratch to ensure data consistency.
    """
    logger.info("🚀 Starting full creator metrics update task")
    
    try:
        metrics_service = CreatorMetricsService()
        
        # Update all creator metrics for all time
        results = metrics_service.update_all_creator_metrics()
        
        logger.info(f"✅ Full creator metrics update task completed:")
        logger.info(f"   Creators updated: {results['creators_updated']}")
        logger.info(f"   Total products substituted: {results['total_products_substituted']}")
        logger.info(f"   Total GMV generated: ${results['total_gmv_generated']}")
        
        # Send notification
        embed = {
            "title": "📊 Weekly Creator Metrics Update",
            "description": "Full creator metrics recalculation completed",
            "color": 0x0099ff,  # Blue
            "fields": [
                {
                    "name": "👥 Total Creators",
                    "value": str(results['creators_updated']),
                    "inline": True
                },
                {
                    "name": "📦 Total Products",
                    "value": str(results['total_products_substituted']),
                    "inline": True
                },
                {
                    "name": "💰 Total GMV",
                    "value": f"${results['total_gmv_generated']:.2f}",
                    "inline": True
                }
            ]
        }
        
        discord_service = DiscordNotificationService()
        discord_service.send_embed_to_channel(embed)
        
        return {
            'success': True,
            'creators_updated': results['creators_updated'],
            'total_products_substituted': results['total_products_substituted'],
            'total_gmv_generated': float(results['total_gmv_generated']),
            'errors_count': len(results['errors'])
        }
        
    except Exception as e:
        logger.error(f"❌ Full creator metrics update task failed: {e}")
        send_error_notification(f"Weekly update failed: {str(e)}")
        raise self.retry(exc=e, countdown=600, max_retries=2)  # Retry after 10 minutes, max 2 times
