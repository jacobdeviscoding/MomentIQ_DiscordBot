from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field


class SearchParamSerializer(serializers.Serializer):
    keyword_type = serializers.CharField(
        max_length=100,
        help_text="Type of keyword search (e.g., 'TARGET_COLLABORATION_NAME')"
    )
    keyword = serializers.CharField(
        max_length=255,
        help_text="Search keyword"
    )


class TargetCollaborationSearchSerializer(serializers.Serializer):
    discord_id = serializers.CharField(
        max_length=100,
        help_text="Discord ID of the user"
    )
    creator_accept_status = serializers.CharField(
        max_length=50,
        required=False,
        default="ALL",
        help_text="Creator acceptance status (default: 'ALL')"
    )
    free_sample_setting = serializers.CharField(
        max_length=50,
        required=False,
        default="ALL",
        help_text="Free sample setting (default: 'ALL')"
    )
    search_param = SearchParamSerializer(
        required=False,
        help_text="Search parameters with keyword type and keyword"
    )
    creator_user_id = serializers.CharField(
        max_length=100,
        required=False,
        help_text="Creator user ID to filter by"
    )
    collaboration_status = serializers.CharField(
        max_length=50,
        required=False,
        default="ONGOING",
        help_text="Collaboration status (default: 'ONGOING')"
    )
    page_size = serializers.IntegerField(
        default=20,
        min_value=1,
        max_value=100,
        help_text="Number of results per page (1-100, default: 20)"
    )
    page_token = serializers.CharField(
        max_length=255,
        required=False,
        help_text="Token for pagination"
    )


class FreeSimpleRuleSerializer(serializers.Serializer):
    has_free_sample = serializers.BooleanField(
        help_text="Whether free samples are available"
    )
    is_sample_approval_exempt = serializers.BooleanField(
        help_text="Whether sample approval is exempt"
    )


class TargetCollaborationSerializer(serializers.Serializer):
    id = serializers.CharField(
        max_length=100,
        help_text="Target collaboration ID"
    )
    name = serializers.CharField(
        max_length=255,
        help_text="Target collaboration name"
    )
    message = serializers.CharField(
        max_length=1000,
        help_text="Collaboration message"
    )
    start_time = serializers.IntegerField(
        help_text="Start time as Unix timestamp"
    )
    end_time = serializers.IntegerField(
        help_text="End time as Unix timestamp"
    )
    update_time = serializers.IntegerField(
        help_text="Update time as Unix timestamp"
    )
    creator_inivited_count = serializers.IntegerField(
        help_text="Number of creators invited"
    )
    showcase_creator_count = serializers.IntegerField(
        help_text="Number of showcase creators"
    )
    content_creator_count = serializers.IntegerField(
        help_text="Number of content creators"
    )
    product_count = serializers.IntegerField(
        help_text="Number of products in collaboration"
    )
    free_sample_rule = FreeSimpleRuleSerializer(
        help_text="Free sample rule details"
    )
    type = serializers.CharField(
        max_length=50,
        help_text="Collaboration type (e.g., 'STANDARD')"
    )


class TargetCollaborationDataSerializer(serializers.Serializer):
    total_count = serializers.IntegerField(
        help_text="Total number of target collaborations"
    )
    next_page_token = serializers.CharField(
        max_length=255,
        required=False,
        allow_null=True,
        help_text="Token for next page pagination"
    )
    target_collaborations = TargetCollaborationSerializer(
        many=True,
        help_text="List of target collaborations"
    )


class TargetCollaborationResponseSerializer(serializers.Serializer):
    code = serializers.IntegerField(
        help_text="Response code (0 for success)"
    )
    data = TargetCollaborationDataSerializer(
        help_text="Response data containing target collaborations"
    )
    message = serializers.CharField(
        max_length=255,
        help_text="Response message"
    )
    request_id = serializers.CharField(
        max_length=100,
        help_text="Unique request identifier"
    )
