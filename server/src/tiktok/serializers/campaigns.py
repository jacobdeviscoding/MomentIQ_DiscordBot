from rest_framework import serializers
from integration.tiktok import CampaignStatus


class CampaignSearchSerializer(serializers.Serializer):
    campaign_type = serializers.CharField(
        max_length=50,
        required=False,
        default="MY_CAMPAIGNS",
        help_text="Type of campaigns (default: 'MY_CAMPAIGNS')"
    )
    query_type_filter = serializers.CharField(
        max_length=50,
        required=False,
        default="DEFAULT",
        help_text="Query type filter (default: 'DEFAULT')"
    )
    status = serializers.ChoiceField(
        choices=[(status.value, status.value) for status in CampaignStatus],
        required=False,
        help_text="Campaign status filter. Valid values: READY, UPCOMING, ONGOING, CLOSED"
    )
    category_asset_cipher = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Category asset cipher for filtering"
    )


class CampaignSerializer(serializers.Serializer):
    id = serializers.CharField(
        max_length=100,
        help_text="Campaign ID"
    )
    name = serializers.CharField(
        max_length=255,
        help_text="Campaign name"
    )
    status = serializers.CharField(
        max_length=50,
        help_text="Campaign status (e.g., 'READY')"
    )
    registration_start_time = serializers.IntegerField(
        help_text="Registration start time as Unix timestamp"
    )
    registration_end_time = serializers.IntegerField(
        help_text="Registration end time as Unix timestamp"
    )
    campaign_start_time = serializers.IntegerField(
        help_text="Campaign start time as Unix timestamp"
    )
    campaign_end_time = serializers.IntegerField(
        help_text="Campaign end time as Unix timestamp"
    )


class CampaignDataSerializer(serializers.Serializer):
    campaigns = CampaignSerializer(
        many=True,
        help_text="List of campaigns"
    )
    next_page_token = serializers.CharField(
        max_length=255,
        required=False,
        allow_null=True,
        help_text="Token for next page pagination"
    )
    total_count = serializers.IntegerField(
        help_text="Total number of campaigns"
    )


class CampaignResponseSerializer(serializers.Serializer):
    code = serializers.IntegerField(
        help_text="Response code (0 for success)"
    )
    data = CampaignDataSerializer(
        help_text="Response data containing campaigns"
    )
    message = serializers.CharField(
        max_length=255,
        help_text="Response message"
    )
    request_id = serializers.CharField(
        max_length=100,
        help_text="Unique request identifier"
    )
