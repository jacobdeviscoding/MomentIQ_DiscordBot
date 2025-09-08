from rest_framework import serializers


class CampaignSearchSerializer(serializers.Serializer):
    discord_id = serializers.CharField(
        max_length=100,
        help_text="Discord ID of the user"
    )
    page_token = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Token for pagination"
    )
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
    page_size = serializers.IntegerField(
        required=False,
        default=20,
        min_value=1,
        max_value=100,
        help_text="Number of campaigns per page (default: 20)"
    )
    status = serializers.CharField(
        max_length=50,
        required=False,
        help_text="Campaign status filter (e.g., 'READY')"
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
