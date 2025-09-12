from rest_framework import serializers


class SampleApplicationSearchSerializer(serializers.Serializer):
    """Serializer for sample application search request."""
    
    discord_id = serializers.CharField(
        max_length=100,
        help_text="Discord ID of the user"
    )
    application_statuses = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        help_text="List of application statuses to filter by (e.g., ['PENDING', 'APPROVED']). Defaults to ['PENDING', 'AWAITING_SHIPMENT'] if not provided."
    )


class SampleProductSerializer(serializers.Serializer):
    """Serializer for sample product information."""
    
    id = serializers.CharField(
        max_length=100,
        help_text="Sample product ID"
    )
    sku_id = serializers.CharField(
        max_length=100,
        help_text="SKU ID"
    )
    sku_sale_property_value_names = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
        help_text="SKU sale property value names (e.g., ['Default', 'Red', 'Large Size'])"
    )


class CreatorFulfillmentSerializer(serializers.Serializer):
    """Serializer for creator fulfillment information."""
    
    id = serializers.CharField(
        max_length=100,
        help_text="Creator fulfillment ID"
    )
    expiration_time = serializers.IntegerField(
        help_text="Expiration time timestamp"
    )
    total_suspend_duration = serializers.IntegerField(
        help_text="Total suspend duration"
    )
    status = serializers.CharField(
        max_length=50,
        help_text="Fulfillment status (e.g., 'PENDING')"
    )
    bound_product_status = serializers.CharField(
        max_length=50,
        help_text="Bound product status (e.g., 'LIVE')"
    )


class SampleApplicationSerializer(serializers.Serializer):
    """Serializer for individual sample application."""
    
    id = serializers.CharField(
        max_length=100,
        help_text="Sample application ID"
    )
    sample_product = SampleProductSerializer(
        help_text="Sample product information"
    )
    main_order_id = serializers.CharField(
        max_length=100,
        help_text="Main order ID"
    )
    activity_id = serializers.CharField(
        max_length=100,
        help_text="Activity ID"
    )
    status = serializers.CharField(
        max_length=50,
        help_text="Application status (e.g., 'Pending')"
    )
    creator_fulfillment = CreatorFulfillmentSerializer(
        help_text="Creator fulfillment information"
    )


class SampleApplicationResponseSerializer(serializers.Serializer):
    """Serializer for sample application search response."""
    
    sample_applications = SampleApplicationSerializer(
        many=True,
        help_text="List of sample applications"
    )
    total_count = serializers.IntegerField(
        help_text="Total count of sample applications"
    )
