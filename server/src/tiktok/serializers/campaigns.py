from rest_framework import serializers
from integration.tiktok import CampaignStatus


class CampaignSearchSerializer(serializers.Serializer):
    campaign_type = serializers.CharField(
        max_length=50,
        required=False,
        default="MY_CAMPAIGNS",
        help_text="Type of campaigns. Options: MY_CAMPAIGNS, EXCLUSIVE_TIKTOK_SHOP, SELLER_CAMPAIGNS, GS_SELLING_CAMPAIGNS (default: 'MY_CAMPAIGNS')"
    )
    query_type_filter = serializers.ChoiceField(
        choices=[
            ("DEFAULT", "DEFAULT"),
            ("AVAILABLE", "AVAILABLE"),
            ("JOINED", "JOINED"),
            ("MARKETPLACE", "MARKETPLACE")
        ],
        required=False,
        default="DEFAULT",
        help_text="Query type filter. EXCLUSIVE_TIKTOK_SHOP: AVAILABLE/JOINED. SELLER_CAMPAIGNS: MARKETPLACE/JOINED. GS_SELLING_CAMPAIGNS: DEFAULT. Others: DEFAULT"
    )
    status = serializers.ChoiceField(
        choices=[(status.value, status.value) for status in CampaignStatus] + [("UNSPECIFIED", "UNSPECIFIED")],
        required=False,
        help_text="Campaign status filter. Valid values: READY, UPCOMING, ONGOING, CLOSED, UNSPECIFIED (for EXCLUSIVE_TIKTOK_SHOP)"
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
        help_text="Campaign status (e.g., 'ONGOING')"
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
    product_count = serializers.IntegerField(
        help_text="Number of products associated with this campaign"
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
