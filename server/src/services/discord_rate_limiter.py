"""
Discord Rate Limiter - Background task processor for queued messages
"""

import time
import threading
from typing import Dict, Any
from core.logger import logger
from .discord_notifications import DiscordNotificationService


class DiscordRateLimiterProcessor:
    """Background processor for handling queued Discord messages."""
    
    def __init__(self, notification_service: DiscordNotificationService):
        self.notification_service = notification_service
        self.is_running = False
        self.thread = None
    
    def start(self):
        """Start the background processor."""
        if self.is_running:
            logger.warning("Rate limiter processor is already running")
            return
        
        self.is_running = True
        self.thread = threading.Thread(target=self._process_loop, daemon=True)
        self.thread.start()
        logger.info("Discord rate limiter processor started")
    
    def stop(self):
        """Stop the background processor."""
        self.is_running = False
        if self.thread:
            self.thread.join()
        logger.info("Discord rate limiter processor stopped")
    
    def _process_loop(self):
        """Main processing loop that runs in background."""
        while self.is_running:
            try:
                # Process queued messages every 30 seconds
                sent_count = self.notification_service.process_queued_messages()
                
                if sent_count > 0:
                    logger.info(f"Background processor sent {sent_count} queued messages")
                
                # Wait before next processing cycle
                time.sleep(30)
                
            except Exception as e:
                logger.error(f"Error in rate limiter processor: {e}")
                time.sleep(60)  # Wait longer on error


# Usage example function
def send_updates_to_users_safely(updates_data: Dict[str, Any]) -> Dict[str, int]:
    """
    Example function showing how to send updates to users with rate limiting.
    
    Args:
        updates_data: Dictionary with user updates
        
    Returns:
        Results dictionary
    """
    # Initialize the service
    discord_service = DiscordNotificationService()
    
    # Start background processor
    processor = DiscordRateLimiterProcessor(discord_service)
    processor.start()
    
    try:
        # Group updates by user
        updates_by_user = {}
        
        for update in updates_data.get('updates', []):
            discord_id = update.get('discord_id')
            if not discord_id:
                continue
            
            # Create embed for this update
            embed = {
                "title": f"🎉 Showcase Updated • {update.get('creator', 'Creator')}",
                "description": f"**{update.get('product_name', 'Product')}** • {update.get('shop_name', 'Shop')}\n📊 **{update.get('old_commission', '0')}%** → **{update.get('new_commission', '0')}%** (+{update.get('improvement', '0')}%)",
                "color": 0x00ff00,
                "fields": [
                    {
                        "name": "🕐 Updated",
                        "value": "Just now",
                        "inline": True
                    }
                ]
            }
            
            # Add thumbnail if available
            if update.get('main_image'):
                embed["thumbnail"] = {"url": update['main_image']}
            
            # Group by user
            if discord_id not in updates_by_user:
                updates_by_user[discord_id] = []
            updates_by_user[discord_id].append(embed)
        
        # Send updates with rate limiting
        results = discord_service.send_showcase_updates_to_users(updates_by_user)
        
        return results
        
    finally:
        # Clean up
        processor.stop()


# Global processor instance (optional)
_global_processor = None

def get_global_processor() -> DiscordRateLimiterProcessor:
    """Get or create global processor instance."""
    global _global_processor
    if _global_processor is None:
        service = DiscordNotificationService()
        _global_processor = DiscordRateLimiterProcessor(service)
        _global_processor.start()
    return _global_processor
