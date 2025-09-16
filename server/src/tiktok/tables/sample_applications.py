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


class NewSampleApplication(CreatedAndUpdatedAtMixin):
    """
    Model to track NEW sample applications when they're detected.
    This is used for notifications and tracking new sample requests.
    """

    creator = models.ForeignKey(
        TTCreator,
        on_delete=models.CASCADE,
        related_name="new_sample_applications",
        help_text="The TikTok creator who got the new sample application"
    )

    discord_id = models.CharField(
        max_length=100,
        help_text="Discord ID of the creator (for easy reference)"
    )

    # Core sample application data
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
        blank=True,
        help_text="Product SKU ID"
    )

    product_title = models.CharField(
        max_length=500,
        blank=True,
        help_text="Product title/name"
    )

    status = models.CharField(
        max_length=50,
        blank=True,
        help_text="Sample application status when detected as NEW"
    )

    sku_sale_property_value_names = models.JSONField(
        default=list,
        help_text="List of SKU property value names (e.g., ['Color: Red', 'Size: M'])"
    )

    # Commission information
    commission_rate = models.IntegerField(
        blank=True,
        null=True,
        help_text="Commission rate from showcase products (e.g., 3000 = 30.00%)"
    )

    # Detection metadata
    detected_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this NEW application was detected"
    )

    sync_run_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="ID of the sync run that detected this (for tracking)"
    )

    # Notification tracking
    notification_sent = models.BooleanField(
        default=False,
        help_text="Whether notification was sent for this NEW application"
    )

    notification_sent_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text="When notification was sent"
    )

    # Reference to the full sample application
    sample_application_record = models.ForeignKey(
        SampleApplication,
        on_delete=models.CASCADE,
        related_name="new_application_records",
        help_text="Reference to the full sample application record"
    )

    class Meta:
        unique_together = ['creator', 'sample_application_id']
        indexes = [
            models.Index(fields=['creator', 'detected_at']),
            models.Index(fields=['discord_id', 'detected_at']),
            models.Index(fields=['sample_application_id']),
            models.Index(fields=['notification_sent', 'detected_at']),
            models.Index(fields=['sync_run_id']),
        ]

    def __str__(self):
        return f"NEW-{self.sample_application_id}-{self.creator.username}-{self.detected_at.strftime('%Y%m%d')}"
