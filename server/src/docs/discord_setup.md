# Discord Notification Setup Guide

## 🎯 Overview

This guide helps you set up Discord notifications for TikTok showcase product updates. When showcase products are replaced with higher commission rates, the system will automatically send notifications to your Discord channel.

## 🔧 Environment Variables

Add these environment variables to your `.env` file or system environment:

### Getting Your Discord Token

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application or select existing one
3. Go to "Bot" section
4. Copy the bot token
5. Make sure the bot has these permissions:
   - Send Messages
   - Embed Links
   - Read Message History

### Getting Your Channel ID

1. Enable Developer Mode in Discord (User Settings > Advanced > Developer Mode)
2. Right-click on your target channel
3. Select "Copy ID"
4. Use this ID as your `CHANNEL_ID`

## 📢 Notification Types

### 1. Individual Showcase Updates

Sent immediately when a showcase product is successfully replaced:

```
🎉 Showcase Product Updated!
Successfully replaced showcase product with higher commission rate!

👤 Creator: @username (creator_name)
🛍️ Product: Product Name
         Shop: Shop Name
📊 Commission Update: 15.00% → 25.00%
                     🚀 +10.00% improvement!
🔗 Product ID: 1729466614083719776
⚡ Method: Automatic
🕐 Updated: 2 minutes ago
🔗 Affiliate Link: https://affiliate-us.tiktok.com/api/v1/share/...
```

### 2. Daily Summary Notifications

Sent after bulk showcase updates (optional):

```
📊 Daily Showcase Update Summary
Processed 15 showcase products for commission improvements

✅ Successful Updates: 12
❌ Failed Updates: 3
📈 Total Commission Improvement: +45.50%

🎯 Recent Updates:
• @user1: 15.00% → 25.00% (+10.00%)
• @user2: 18.00% → 28.00% (+10.00%)
• @user3: 20.00% → 30.00% (+10.00%)
... and 9 more
```

## 🧪 Testing

### Test Discord Connection

```bash
python manage.py test_discord_notifications --test-connection
```

### Test Single Notification

```bash
python manage.py test_discord_notifications --test-single
```

### Test Bulk Summary

```bash
python manage.py test_discord_notifications --test-bulk
```

### Run All Tests

```bash
python manage.py test_discord_notifications --all
```

### Alternative Test Script

```bash
cd server/src
python test_discord_notifications.py
```

## 🔄 Integration Points

### Automatic Notifications

Discord notifications are automatically sent when:

1. **Individual Updates**: `SampleProductMatchingService._replace_showcase_product_with_affiliate_link()` completes successfully
2. **Bulk Updates**: `AffiliateLinkService.replace_showcase_products_with_better_commissions()` completes with successful replacements

### Manual Notifications

You can manually send notifications:

```python
from services.discord_notifications import DiscordNotificationService
from tiktok.models import ShowcaseUpdate

discord_service = DiscordNotificationService()

# Send single notification
showcase_update = ShowcaseUpdate.objects.get(id=123)
discord_service.send_showcase_update_notification(showcase_update)

# Send bulk summary
recent_updates = ShowcaseUpdate.objects.filter(replacement_status='COMPLETED')[:10]
discord_service.send_bulk_update_summary(list(recent_updates), 50)
```

## 🛠️ Configuration Options

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DISCORD_TOKEN` | Discord bot token | None | Yes |
| `CHANNEL_ID` | Discord channel ID for notifications | None | Yes |

### Service Configuration

The `DiscordNotificationService` can be customized:

```python
from services.discord_notifications import DiscordNotificationService

# Custom configuration
discord_service = DiscordNotificationService()
discord_service.channel_id = "your_custom_channel_id"
```

## 🔍 Troubleshooting

### Common Issues

1. **Bot Authentication Failed**
   - Check your `DISCORD_TOKEN` is correct
   - Ensure bot is added to your Discord server
   - Verify bot has necessary permissions

2. **Cannot Access Channel**
   - Check your `CHANNEL_ID` is correct
   - Ensure bot has access to the channel
   - Verify channel exists and bot is in the server

3. **Messages Not Sending**
   - Check bot permissions (Send Messages, Embed Links)
   - Verify channel is not read-only
   - Check Discord API rate limits

### Debug Mode

Enable debug logging to see detailed Discord API interactions:

```python
import logging
logging.getLogger('services.discord_notifications').setLevel(logging.DEBUG)
```

### Test Connection

```python
from services.discord_notifications import DiscordNotificationService

discord_service = DiscordNotificationService()
if discord_service.test_connection():
    print("✅ Discord setup is working!")
else:
    print("❌ Discord setup needs attention")
```

## 📋 Next Steps

1. Set up your Discord bot and get the token
2. Add environment variables to your `.env` file
3. Run connection tests to verify setup
4. Test with sample notifications
5. Monitor your Discord channel for real showcase updates

## 🎉 Features

- **Real-time notifications** for individual showcase updates
- **Bulk summaries** for daily processing results
- **Rich embeds** with detailed commission information
- **Username resolution** from Discord user IDs
- **Error handling** that doesn't break the main workflow
- **Configurable** via environment variables
- **Testable** with management commands and test scripts
