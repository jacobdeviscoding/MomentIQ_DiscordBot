from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field


class BrandStats(serializers.Serializer):
    last_30d_gmv = serializers.CharField(max_length=30)


class ProductLinkSerializer(serializers.Serializer):
    link = serializers.URLField(help_text="Product URL")
    id = serializers.CharField(max_length=100, help_text="Product identifier")
    commission_rate = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=0,
        max_value=100,
        help_text="Commission rate as percentage (0-100)",
    )


class ShowCaseProductAddSerializer(serializers.Serializer):

    products = ProductLinkSerializer(
        many=True,
        required=False,
        help_text="A list of unique product link objects with commission rates. Max 20 items.",
    )
    discord_id = serializers.CharField(max_length=255, help_text="User discord_id.")
    brand_stats = BrandStats()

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
