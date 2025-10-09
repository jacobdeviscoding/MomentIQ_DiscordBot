from rest_framework import serializers


class GenerateAffiliateLinkSerializer(serializers.Serializer):
    """Serializer for generating affiliate links"""
    
    campaign_id = serializers.CharField(
        max_length=100,
        help_text='TikTok campaign ID (e.g., "7373988288167036678")',
        style={'placeholder': '7373988288167036678'}
    )
    
    product_id = serializers.CharField(
        max_length=100,
        help_text='TikTok product ID (e.g., "1730064726487763199")',
        style={'placeholder': '1730064726487763199'}
    )
    
    creator_commission_rate = serializers.IntegerField(
        min_value=100,
        max_value=5000,
        help_text='Commission rate as integer (1000 = 10.00%, 2200 = 22.00%)',
        style={'placeholder': 2200}
    )
    
    creator = serializers.CharField(
        max_length=200,
        required=False,
        default='test_creator',
        help_text='Creator username (optional, for tracking)',
        style={'placeholder': 'john_creator'}
    )
    
    discord_id = serializers.CharField(
        max_length=100,
        required=False,
        default='000000000000000000',
        help_text='Creator Discord ID (optional, for tracking)',
        style={'placeholder': '123456789012345678'}
    )
    
    save_to_database = serializers.BooleanField(
        required=False,
        default=False,
        help_text='Whether to save the generated link to database'
    )


class AffiliateLinkResponseSerializer(serializers.Serializer):
    """Serializer for affiliate link response"""
    
    success = serializers.BooleanField()
    message = serializers.CharField()
    
    class DataSerializer(serializers.Serializer):
        affiliate_link = serializers.URLField(help_text='Generated affiliate promotion link')
        link_id = serializers.CharField(help_text='TikTok link ID')
        campaign_id = serializers.CharField()
        product_id = serializers.CharField()
        creator_commission_rate = serializers.IntegerField()
        commission_percentage = serializers.CharField(help_text='Formatted commission percentage (e.g., "22.00%")')
        creator = serializers.CharField()
        discord_id = serializers.CharField()
        database_record_id = serializers.IntegerField(required=False, help_text='Database record ID (if saved)')
    
    data = DataSerializer()
    api_response_time = serializers.CharField(help_text='API response time (e.g., "1.23s")')
    total_response_time = serializers.CharField(help_text='Total response time (e.g., "1.45s")')
    generated_at = serializers.DateTimeField(help_text='When the link was generated')


class AffiliateLinkErrorSerializer(serializers.Serializer):
    """Serializer for affiliate link error response"""
    
    error = serializers.CharField(help_text='Error message describing what went wrong')
