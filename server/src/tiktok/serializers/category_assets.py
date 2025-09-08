from rest_framework import serializers


class CategoryAssetRequestSerializer(serializers.Serializer):
    discord_id = serializers.CharField(
        max_length=100,
        help_text="Discord ID of the user"
    )


class CategorySerializer(serializers.Serializer):
    id = serializers.IntegerField(
        help_text="Category ID"
    )
    name = serializers.CharField(
        max_length=255,
        help_text="Category name"
    )


class CategoryAssetSerializer(serializers.Serializer):
    cipher = serializers.CharField(
        max_length=255,
        help_text="Category asset cipher"
    )
    target_market = serializers.CharField(
        max_length=10,
        help_text="Target market (e.g., 'US')"
    )
    category = CategorySerializer(
        help_text="Category information"
    )


class CategoryAssetDataSerializer(serializers.Serializer):
    category_assets = CategoryAssetSerializer(
        many=True,
        help_text="List of category assets"
    )


class CategoryAssetResponseSerializer(serializers.Serializer):
    code = serializers.IntegerField(
        help_text="Response code (0 for success)"
    )
    data = CategoryAssetDataSerializer(
        help_text="Response data containing category assets"
    )
    message = serializers.CharField(
        max_length=255,
        help_text="Response message"
    )
    request_id = serializers.CharField(
        max_length=100,
        help_text="Unique request identifier"
    )


class SavedCategoryAssetSerializer(serializers.Serializer):
    cipher = serializers.CharField(
        max_length=255,
        help_text="Category asset cipher"
    )
    target_market = serializers.CharField(
        max_length=10,
        help_text="Target market"
    )
    category_id = serializers.IntegerField(
        help_text="Category ID"
    )
    category_name = serializers.CharField(
        max_length=255,
        help_text="Category name"
    )
    created_at = serializers.DateTimeField(
        help_text="When the category asset was saved"
    )
    updated_at = serializers.DateTimeField(
        help_text="When the category asset was last updated"
    )
