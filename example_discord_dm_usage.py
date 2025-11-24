"""
Example usage of Discord DM system with rate limiting
"""

from server.src.services.discord_notifications import DiscordNotificationService
from server.src.services.discord_rate_limiter import DiscordRateLimiterProcessor

def example_send_individual_updates():
    """Example: Send individual updates to users"""
    
    # Initialize service
    discord_service = DiscordNotificationService()
    
    # Example user updates (this would come from your database)
    user_updates = [
        {
            'discord_id': '1282720847378911234',
            'creator': 'bestieshopfinds',
            'product_name': 'Meoky 40oz Tumbler,Stainless Steel Thermos Cup,Keeps Drinks Hot&Cold,Food Safe,Non-Slip Base,Easy-Clean,Fits Car Cup Holders,Festive Gift',
            'shop_name': 'TechStore',
            'old_commission': 8.5,
            'new_commission': 12.0,
            'improvement': 3.5,
            'main_image': 'https://p16-oec-ttp.tiktokcdn-us.com/tos-useast5-i-omjb5zjo8w-tx/760b720db4064f3a92f5dc8efbdcba8e~tplv-omjb5zjo8w-resize-webp:800:800.jpeg'
        },
        {
            'discord_id': '1282720847378911234',  # Same user, second update
            'creator': 'bestieshopfinds',
            'product_name': 'Newly packaged AGICEA 12-piece ice maker cleaner descaling agent, upgraded formula, suitable for household ice maker cleaner, ice machine cleaner',
            'shop_name': 'AccessoryHub',
            'old_commission': 5.0,
            'new_commission': 8.5,
            'improvement': 3.5,
            'main_image': 'https://p16-oec-ttp.tiktokcdn-us.com/tos-useast5-i-omjb5zjo8w-tx/95e84c4ad96b402380591d712f4874c8~tplv-omjb5zjo8w-resize-webp:800:800.jpeg'
        },
        {
            'discord_id': '1282720847378911234',  # Different user
            'creator': 'bestieshopfinds',
            'product_name': 'CKSO Royal Dark Night Purple Structured Handbag: Premium Suede Bag with Top Handle & Adjustable Crossbody Strap - Elegant for Party, Dating, Daily',
            'shop_name': 'WearableTech',
            'old_commission': 10.0,
            'new_commission': 15.0,
            'improvement': 5.0,
            'main_image': 'https://p16-oec-ttp.tiktokcdn-us.com/tos-useast5-i-omjb5zjo8w-tx/f1650fa4aba14eb5a2f9d3230d50f856~tplv-omjb5zjo8w-resize-webp:800:800.jpeg'
        }
    ]
    
    # Group updates by user
    updates_by_user = {}
    for update in user_updates:
        discord_id = update['discord_id']
        
        # Create embed
        embed = {
            "title": f"🎉 Showcase Updated • {update['creator']}",
            "description": f"**{update['product_name']}** • {update['shop_name']}\n📊 **{update['old_commission']:.1f}%** → **{update['new_commission']:.1f}%** (+{update['improvement']:.1f}%)",
            "color": 0x00ff00,
            "fields": [
                {
                    "name": "🕐 Updated",
                    "value": "Just now",
                    "inline": True
                }
            ]
        }
        
        if update.get('main_image'):
            embed["thumbnail"] = {"url": update['main_image']}
        
        if discord_id not in updates_by_user:
            updates_by_user[discord_id] = []
        updates_by_user[discord_id].append(embed)
    
    # Send with rate limiting
    results = discord_service.send_showcase_updates_to_users(updates_by_user)
    
    print(f"✅ Sent: {results['sent']}")
    print(f"⏳ Queued: {results['queued']}")
    print(f"❌ Failed: {results['failed']}")
    
    return results


def example_with_background_processor():
    """Example: Using background processor for queued messages"""
    
    # Initialize service and processor
    discord_service = DiscordNotificationService()
    processor = DiscordRateLimiterProcessor(discord_service)
    
    # Start background processor
    processor.start()
    
    try:
        # Send some updates (some might get queued)
        results = example_send_individual_updates()
        
        print(f"Initial send complete. Queued messages: {len(discord_service.message_queue)}")
        
        # Background processor will automatically handle queued messages
        # You can also manually process them:
        import time
        time.sleep(5)  # Wait a bit
        
        processed = discord_service.process_queued_messages()
        print(f"Manually processed {processed} queued messages")
        
    finally:
        # Clean up
        processor.stop()


def example_rate_limit_configuration():
    """Example: Customizing rate limits"""
    
    discord_service = DiscordNotificationService()
    
    # Customize rate limits (optional)
    discord_service.rate_limit_per_user = 3    # Max 3 DMs per user per hour
    discord_service.rate_limit_global = 30     # Max 30 DMs total per minute  
    discord_service.delay_between_dms = 3      # 3 seconds between each DM
    
    print("✅ Rate limits configured:")
    print(f"   Per user: {discord_service.rate_limit_per_user} messages/hour")
    print(f"   Global: {discord_service.rate_limit_global} messages/minute")
    print(f"   Delay: {discord_service.delay_between_dms} seconds between messages")


if __name__ == "__main__":
    print("🤖 Discord DM Rate Limiting Examples")
    print("=" * 50)
    
    # Example 1: Basic usage
    print("\n1. Basic individual updates:")
    example_send_individual_updates()
    
    # Example 2: With background processor
    print("\n2. With background processor:")
    example_with_background_processor()
    
    # Example 3: Rate limit configuration
    print("\n3. Rate limit configuration:")
    example_rate_limit_configuration()
