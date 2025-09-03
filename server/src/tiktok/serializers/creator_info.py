from rest_framework import serializers


class CreatorInfoSerializer(serializers.Serializer):
    username = serializers.CharField(
        max_length=255,
        allow_null=True,
        help_text="TikTok creator username"
    )
    discord_id = serializers.CharField(
        max_length=100,
        help_text="Discord ID of the user"
    )
    creator_user_id = serializers.CharField(
        max_length=255,
        allow_null=True,
        help_text="TikTok creator user ID"
    )
    access_token = serializers.CharField(
        max_length=255,
        help_text="Access token (masked for security)"
    )
    created_at = serializers.DateTimeField(
        help_text="When the creator was first registered"
    )
    updated_at = serializers.DateTimeField(
        help_text="When the creator info was last updated"
    )


class CreatorInfoRequestSerializer(serializers.Serializer):
    discord_id = serializers.CharField(
        max_length=100,
        help_text="Discord ID of the user to retrieve info for"
    )


class CreatorInfoResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField(
        help_text="Whether the request was successful"
    )
    data = CreatorInfoSerializer(
        allow_null=True,
        help_text="Creator information if found"
    )
    message = serializers.CharField(
        max_length=255,
        help_text="Response message"
    )
