from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field
from decimal import Decimal


class BrandStats(serializers.Serializer):
    last_30d_gmv = serializers.CharField(max_length=30)


class ProductLinkSerializer(serializers.Serializer):
    link = serializers.URLField(help_text="Product URL")
    id = serializers.CharField(max_length=100, help_text="Product identifier")
    commission_rate = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal('0'),
        max_value=Decimal('100'),
        help_text="Commission rate as percentage (0-100)",
    )


class ShowCaseProductAddSerializer(serializers.Serializer):

    products = ProductLinkSerializer(
        many=True,
        required=False,
        help_text="A list of unique product link objects with commission rates. Max 20 items.",
    )
    discord_id = serializers.CharField(max_length=255, help_text="User discord_id.")

    def validate_products(self, value):
        if not value:
            return value

        if len(value) > 20:
            raise serializers.ValidationError("Maximum 20 items allowed.")

        # Check for duplicate product IDs
        seen_product_ids = set()
        seen_links = set()

        for idx, product_data in enumerate(value):
            product_id = product_data["id"]
            link = product_data["link"]

            # Check duplicate product IDs
            if product_id in seen_product_ids:
                raise serializers.ValidationError(
                    f"Duplicate product ID '{product_id}' found at index {idx}. Each product ID must be unique."
                )
            seen_product_ids.add(product_id)

            if link in seen_links:
                raise serializers.ValidationError(
                    f"Duplicate product link '{link}' found at index {idx}. Each link must be unique."
                )
            seen_links.add(link)

        return value


class GetShowcaseProductsSerializer(serializers.Serializer):
    """Serializer for getting showcase products request."""

    discord_id = serializers.CharField(
        max_length=255,
        help_text="Discord ID of the creator"
    )


class ShowcaseProductSerializer(serializers.Serializer):
    """Serializer for individual showcase product."""

    id = serializers.CharField(help_text="Product ID")
    title = serializers.CharField(help_text="Product title")
    image = serializers.URLField(help_text="Product image URL", required=False)
    price = serializers.CharField(help_text="Product price", required=False)
    commission_rate = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Commission rate as percentage",
        required=False
    )
    status = serializers.CharField(help_text="Product status", required=False)
    shop_name = serializers.CharField(help_text="Shop name", required=False)
    shop_id = serializers.CharField(help_text="Shop ID", required=False)


class GetShowcaseProductsResponseSerializer(serializers.Serializer):
    """Serializer for showcase products response."""

    products = ShowcaseProductSerializer(many=True, help_text="List of showcase products")
    total_count = serializers.IntegerField(help_text="Total number of products")


class DirectShowcaseAddSerializer(serializers.Serializer):
    """
    Serializer for direct showcase add - skips comparison for faster response.
    Only requires affiliate links and discord_id.
    """

    discord_id = serializers.CharField(
        max_length=255,
        help_text="Discord ID of the creator"
    )
    affiliate_links = serializers.ListField(
        child=serializers.URLField(),
        help_text="List of affiliate link URLs to add to showcase. Max 20 items.",
        min_length=1,
        max_length=20
    )

    def validate_affiliate_links(self, value):
        if len(value) > 20:
            raise serializers.ValidationError("Maximum 20 affiliate links allowed.")

        # Check for duplicates
        if len(value) != len(set(value)):
            raise serializers.ValidationError("Duplicate affiliate links are not allowed.")

        return value
