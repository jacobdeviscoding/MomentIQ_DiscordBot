from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin
from .creator import TTCreator


class SampleApplication(CreatedAndUpdatedAtMixin):
    """
    Model to store TikTok Sample Application information.
    """
    
    creator = models.ForeignKey(
        TTCreator,
        on_delete=models.CASCADE,
        related_name="sample_applications",
        help_text="The TikTok creator who requested the sample"
    )
    
    # Sample Application fields
    sample_application_id = models.CharField(
        max_length=100,
        help_text="TikTok sample application ID"
    )
    
    sample_product_id = models.CharField(
        max_length=100,
        help_text="TikTok sample product ID"
    )
    
    sku_id = models.CharField(
        max_length=100,
        help_text="SKU ID of the sample product"
    )
    
    sku_sale_property_value_names = models.JSONField(
        default=list,
        help_text="SKU sale property value names (e.g., ['Default', 'Red', 'Large'])"
    )
    
    main_order_id = models.CharField(
        max_length=100,
        default="0",
        help_text="Main order ID"
    )
    
    activity_id = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Activity ID"
    )
    
    status = models.CharField(
        max_length=50,
        help_text="Application status (e.g., 'PENDING', 'APPROVED', 'AWAITING_SHIPMENT')"
    )
    
    # Creator fulfillment fields
    creator_fulfillment_id = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Creator fulfillment ID"
    )
    
    expiration_time = models.IntegerField(
        null=True,
        blank=True,
        help_text="Expiration time timestamp"
    )
    
    total_suspend_duration = models.IntegerField(
        null=True,
        blank=True,
        help_text="Total suspend duration"
    )
    
    fulfillment_status = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        help_text="Fulfillment status (e.g., 'PENDING', 'UNKNOWN')"
    )
    
    bound_product_status = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        help_text="Bound product status (e.g., 'LIVE', 'UNKNOWN')"
    )
    
    # Metadata
    last_synced_at = models.DateTimeField(
        auto_now=True,
        help_text="Last time this record was synced from TikTok API"
    )
    
    class Meta:
        unique_together = ['creator', 'sample_application_id']
        indexes = [
            models.Index(fields=['creator', 'status']),
            models.Index(fields=['sample_application_id']),
            models.Index(fields=['sample_product_id']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"SampleApp-{self.sample_application_id}-{self.creator.username}"
