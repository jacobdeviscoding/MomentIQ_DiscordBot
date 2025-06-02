from rest_framework import serializers

from rest_framework import serializers


class BrandStats(serializers.Serializer):
    last_30d_gmv = serializers.CharField(max_length=30)
    approval_rate = serializers.CharField(max_length=30)


class ShowCaseProductAddSerializer(serializers.Serializer):
    ADD_TYPE_CHOICES = (("PRODUCT_LINK", "PRODUCT_LINK"),)

    add_type = serializers.ChoiceField(
        choices=ADD_TYPE_CHOICES,
        required=True,
        help_text="Specifies how products are added to the showcase.",
    )

    product_links = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        max_length=20,
        help_text="A list of product identifiers. Required when add_type is PRODUCT_ID. Max 20 items.",
    )

    discord_id = serializers.CharField(max_length=255, help_text="User discord_id.")
    brand_stats = BrandStats()

    def validate(self, data):
        add_type = data.get("add_type")

        if add_type == "PRODUCT_LINK":
            if not data.get("product_links"):
                raise serializers.ValidationError(
                    {
                        "product_links": "This field is required when add_type is PRODUCT_ID."
                    }
                )

        return data
