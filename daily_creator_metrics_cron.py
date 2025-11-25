"""
Daily cron job to update creator metrics
Run this after your showcase updates cron job completes
"""

import os
import sys
import django
from datetime import datetime

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')
django.setup()

from services.creator_metrics_service import CreatorMetricsService
from services.discord_notifications import DiscordNotificationService
from core.logger import logger


def run_daily_creator_metrics_update():
    """
    Daily cron job to update creator metrics after showcase updates
    """
    logger.info("🚀 Starting daily creator metrics update cron job")
    
    try:
        # Initialize metrics service
        metrics_service = CreatorMetricsService()
        
        # Update metrics for creators who had updates in the last 25 hours
        # (25 hours to account for any timing differences with showcase updates cron)
        results = metrics_service.update_metrics_for_recent_updates(hours=25)
        
        logger.info(f"✅ Daily creator metrics update completed:")
        logger.info(f"   Creators updated: {results['creators_updated']}")
        logger.info(f"   Total products substituted: {results['total_products_substituted']}")
        logger.info(f"   Total GMV generated: ${results['total_gmv_generated']}")
        
        if results['errors']:
            logger.warning(f"   Errors encountered: {len(results['errors'])}")
            for error in results['errors']:
                logger.error(f"   - {error}")
        
        # Send Discord notification about the update (optional)
        send_metrics_update_notification(results)
        
        return results
        
    except Exception as e:
        logger.error(f"❌ Daily creator metrics update failed: {e}")
        
        # Send error notification
        send_error_notification(str(e))
        
        raise


def send_metrics_update_notification(results):
    """
    Send Discord notification about metrics update completion
    """
    try:
        discord_service = DiscordNotificationService()
        
        # Create embed for metrics update notification
        embed = {
            "title": "📊 Creator Metrics Updated",
            "description": f"Daily creator metrics update completed successfully",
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
        
        # Send to admin channel (you can customize the channel)
        success = discord_service.send_embed_to_channel(embed)
        
        if success:
            logger.info("📤 Sent Discord notification about metrics update")
        else:
            logger.warning("⚠️ Failed to send Discord notification")
            
    except Exception as e:
        logger.error(f"Error sending metrics update notification: {e}")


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


def run_weekly_full_metrics_update():
    """
    Weekly cron job to do a full metrics recalculation (all time)
    Run this once a week to ensure data consistency
    """
    logger.info("🚀 Starting weekly full creator metrics update")
    
    try:
        metrics_service = CreatorMetricsService()
        
        # Update all creator metrics for all time
        results = metrics_service.update_all_creator_metrics()
        
        logger.info(f"✅ Weekly full creator metrics update completed:")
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
        
        return results
        
    except Exception as e:
        logger.error(f"❌ Weekly creator metrics update failed: {e}")
        send_error_notification(f"Weekly update failed: {str(e)}")
        raise


if __name__ == "__main__":
    # Check command line argument for weekly vs daily
    if len(sys.argv) > 1 and sys.argv[1] == "weekly":
        run_weekly_full_metrics_update()
    else:
        run_daily_creator_metrics_update()
