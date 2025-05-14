from rest_framework import serializers

from rest_framework import serializers

class ShowCaseProductAddSerializer(serializers.Serializer):
    ADD_TYPE_CHOICES = (
        ('PRODUCT_ID', 'PRODUCT_ID'),
        ('PRODUCT_LINK', 'PRODUCT_LINK'),
    )
    
    add_type = serializers.ChoiceField(
        choices=ADD_TYPE_CHOICES,
        required=True,
        help_text="Specifies how products are added to the showcase."
    )
    
    product_ids = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        max_length=20,
        help_text="A list of product identifiers. Required when add_type is PRODUCT_ID. Max 20 items."
    )
    
    product_link = serializers.CharField(
        required=False,
        help_text="A product URL. Required when add_type is PRODUCT_LINK."
    )
    discord_id = serializers.CharField(
        max_length=255,
        help_text="User discord_id."
    )
    
    def validate(self, data):
        add_type = data.get('add_type')
        
        if add_type == 'PRODUCT_ID':
            if not data.get('product_ids'):
                raise serializers.ValidationError({
                    "product_ids": "This field is required when add_type is PRODUCT_ID."
                })
            if 'product_link' in data:
                raise serializers.ValidationError({
                    "product_link": "This field should not be provided when add_type is PRODUCT_ID."
                })
        
        elif add_type == 'PRODUCT_LINK':
            if not data.get('product_link'):
                raise serializers.ValidationError({
                    "product_link": "This field is required when add_type is PRODUCT_LINK."
                })
            if 'product_ids' in data:
                raise serializers.ValidationError({
                    "product_ids": "This field should not be provided when add_type is PRODUCT_LINK."
                })
        
        return data
