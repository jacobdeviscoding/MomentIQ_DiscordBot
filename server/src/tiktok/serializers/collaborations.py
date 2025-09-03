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


class ProductCollaborationSerializer(serializers.Serializer):
    id = serializers.CharField(
        max_length=100,
        help_text="Product ID"
    )
    target_commission_rate = serializers.IntegerField(
        help_text="Target commission rate (e.g., 1000 for 10%)"
    )


class SellerContactInfoSerializer(serializers.Serializer):
    email = serializers.EmailField(
        help_text="Seller contact email"
    )


class CreateTargetCollaborationSerializer(serializers.Serializer):
    discord_id = serializers.CharField(
        max_length=100,
        help_text="Discord ID of the user (for authentication only)"
    )
    name = serializers.CharField(
        max_length=255,
        required=False,
        default="test",
        help_text="Name of the target collaboration (default: 'test')"
    )
    message = serializers.CharField(
        max_length=1000,
        required=False,
        default="message",
        help_text="Message for the collaboration (default: 'message')"
    )
    end_time = serializers.CharField(
        max_length=20,
        help_text="End time as timestamp string (e.g., '1715654330')"
    )
    products = ProductCollaborationSerializer(
        many=True,
        required=False,
        help_text="List of products with ID and target commission rate"
    )
    creator_user_ids = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
        help_text="List of creator user IDs to invite"
    )
    seller_contact_info = SellerContactInfoSerializer(
        required=False,
        help_text="Seller contact information (default email: forrest@bemomentiq.com)"
    )
    free_sample_rule = FreeSimpleRuleSerializer(
        required=False,
        help_text="Optional free sample rule settings"
    )


class CreatedTargetCollaborationSerializer(serializers.Serializer):
    id = serializers.CharField(
        max_length=100,
        help_text="Created target collaboration ID"
    )


class TargetCollaborationConflictSerializer(serializers.Serializer):
    creator_user_id = serializers.CharField(
        max_length=100,
        help_text="Creator user ID with conflict"
    )
    product_id = serializers.CharField(
        max_length=100,
        help_text="Product ID with conflict"
    )


class CreateTargetCollaborationDataSerializer(serializers.Serializer):
    target_collaboration = CreatedTargetCollaborationSerializer(
        help_text="Created target collaboration details"
    )
    target_collaboration_conflicts = TargetCollaborationConflictSerializer(
        many=True,
        required=False,
        help_text="List of conflicts if any"
    )


class CreateTargetCollaborationResponseSerializer(serializers.Serializer):
    code = serializers.IntegerField(
        help_text="Response code (0 for success)"
    )
    data = CreateTargetCollaborationDataSerializer(
        help_text="Response data containing created collaboration"
    )
    message = serializers.CharField(
        max_length=255,
        help_text="Response message"
    )
    request_id = serializers.CharField(
        max_length=100,
        help_text="Unique request identifier"
    )
