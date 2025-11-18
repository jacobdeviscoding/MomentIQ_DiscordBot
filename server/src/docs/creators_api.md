# Creators API Documentation

This document provides comprehensive information about the Creators API endpoints for managing TikTok creator data.

## Overview

The Creators API provides endpoints to retrieve and manage information about TikTok creators stored in the system. All creators are stored in the `TTCreator` table with relationships to Discord users. The API now includes Discord username functionality that automatically fetches and stores Discord usernames from the Discord API.

## Features

- **Complete Creator Information**: Access to all creator data including TikTok and Discord details
- **Discord Username Integration**: Automatic fetching of Discord usernames using Discord API
- **Bulk Operations**: Update Discord usernames for all creators or specific ones
- **Real-time Updates**: Discord usernames are automatically updated when creators are created/modified

## Endpoints

### 1. Get All Creators

**Endpoint:** `GET /v1/creators/all/`

**Description:** Retrieves all creators from the TTCreator table with their complete information including total count and Discord usernames.

**Authentication:** None required (AllowAny)

**Parameters:** None

**Response Format:**
```json
{
  "success": true,
  "message": "Successfully retrieved all creators",
  "data": {
    "total_count": 2,
    "creators": [
      {
        "id": 1,
        "discord_id": "123456789012345678",
        "discord_username": "@johndoe",
        "creator_username": "tiktok_creator_1",
        "creator_user_id": "creator_123",
        "avatar_url": "https://example.com/avatar1.jpg",
        "region": "us",
        "created_at": "2024-01-15T10:30:00Z",
        "updated_at": "2024-01-15T10:30:00Z"
      },
      {
        "id": 2,
        "discord_id": "987654321098765432",
        "discord_username": "janedoe#1234",
        "creator_username": "tiktok_creator_2",
        "creator_user_id": "creator_456",
        "avatar_url": "https://example.com/avatar2.jpg",
        "region": "us",
        "created_at": "2024-01-16T14:20:00Z",
        "updated_at": "2024-01-16T14:20:00Z"
      }
    ]
  }
}
```

**Field Descriptions:**
- `total_count`: Total number of creators in the database
- `discord_id`: Discord user ID from the linked User model
- `discord_username`: Discord username fetched from Discord API (format: @username or username#1234)
- `creator_username`: TikTok username
- `creator_user_id`: TikTok user ID
- `avatar_url`: Creator's avatar image URL
- `region`: Creator's region (default: "us")
- `created_at/updated_at`: Timestamps in ISO format

### 2. Update Discord Usernames

**Endpoint:** `POST /v1/creators/update-discord-usernames/`

**Description:** Updates Discord usernames for creators by fetching them from the Discord API. Can update all creators or a specific creator.

**Authentication:** None required (AllowAny)

**Parameters:**
- `discord_id` (optional, query parameter): Discord ID to update specific creator only

**Examples:**

**Update All Creators:**
```bash
POST /v1/creators/update-discord-usernames/
```

**Update Specific Creator:**
```bash
POST /v1/creators/update-discord-usernames/?discord_id=123456789012345678
```

**Response Format:**
```json
{
  "success": true,
  "message": "Discord username update completed. Updated: 5, Skipped: 2, Errors: 0",
  "data": {
    "total_creators": 7,
    "updated_count": 5,
    "skipped_count": 2,
    "error_count": 0
  }
}
```

**Field Descriptions:**
- `total_creators`: Total number of creators processed
- `updated_count`: Number of creators whose Discord usernames were updated
- `skipped_count`: Number of creators skipped (no Discord ID or username unchanged)
- `error_count`: Number of creators that encountered errors during update

## Management Commands

### Update Discord Usernames Command

**Command:** `python manage.py update_discord_usernames`

**Description:** Django management command to update Discord usernames for TTCreator records.

**Options:**
- `--discord-id <discord_id>`: Update specific creator by Discord ID
- `--dry-run`: Show what would be updated without making changes

**Examples:**
```bash
# Update all creators
python manage.py update_discord_usernames

# Update specific creator
python manage.py update_discord_usernames --discord-id=123456789012345678

# Dry run to preview changes
python manage.py update_discord_usernames --dry-run
```

## Discord Username Service

The `DiscordUsernameService` handles all Discord API interactions:

- **Automatic Updates**: Discord usernames are automatically fetched when creators are created or updated
- **Format Handling**: Supports both old format (username#1234) and new format (@username)
- **Error Handling**: Graceful fallback to "User-{discord_id}" format when Discord API is unavailable
- **Rate Limiting**: Respects Discord API rate limits and includes proper error handling

## Environment Configuration

Required environment variables:
- `DISCORD_TOKEN`: Discord bot token for API access

## Error Handling

The API includes comprehensive error handling:
- Invalid Discord IDs return appropriate error messages
- Discord API failures fall back to placeholder usernames
- Database errors are logged and return user-friendly messages
- Network timeouts are handled gracefully

## Testing

Run the test suite:
```bash
python manage.py test api.v1.creators.test_creators_api
```

Or use the comprehensive test script:
```bash
python test_discord_username_feature.py
```
