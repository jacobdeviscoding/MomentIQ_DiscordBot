from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin


class ShowcaseUpdate(CreatedAndUpdatedAtMixin):
    """
    Model to track showcase product replacements with affiliate links.
    
    This model records when a showcase product is replaced with a higher 
    commission affiliate link, providing detailed tracking of the replacement process.
    """
    
    # Creator information
    creator = models.CharField(max_length=200, db_index=True, help_text="Creator username")
    discord_id = models.CharField(max_length=100, db_index=True, help_text="Discord ID")
    
    # Product information
    product_id = models.CharField(max_length=100, db_index=True, help_text="TikTok product ID")
    product_name = models.CharField(max_length=1000, help_text="Product name")
    shop_name = models.CharField(max_length=200, db_index=True, help_text="Shop name")
    
    # Commission rate information
    old_commission_rate = models.IntegerField(null=True, blank=True, help_text="Original sample commission rate (e.g., 1500 = 15.00%)")
    new_commission_rate = models.IntegerField(help_text="New affiliate link commission rate (e.g., 2500 = 25.00%)")
    commission_improvement = models.IntegerField(help_text="Commission rate improvement (new - old)")
    
    # Affiliate link information
    affiliate_link = models.TextField(help_text="The affiliate link used for replacement")
    link_id = models.CharField(max_length=200, null=True, blank=True, help_text="Link ID from TikTok API")

    # Product image
    main_image = models.URLField(max_length=500, blank=True, help_text="Main product image URL (fetched from ShowcaseProduct)")

    # Product pricing for GMV calculation
    lowest_price_formatted = models.CharField(max_length=100, null=True, blank=True, help_text="Formatted lowest price for GMV calculation (e.g., '$19.99')")

    # Replacement process details
    replacement_status = models.CharField(
        max_length=50, 
        default='COMPLETED',
        db_index=True,
        choices=[
            ('PENDING', 'Pending'),
            ('IN_PROGRESS', 'In Progress'),
            ('COMPLETED', 'Completed'),
            ('FAILED', 'Failed'),
            ('ROLLED_BACK', 'Rolled Back'),
        ],
        help_text="Status of the showcase replacement process"
    )
    
    replacement_method = models.CharField(
        max_length=50,
        default='AUTOMATIC',
        choices=[
            ('AUTOMATIC', 'Automatic (via daily workflow)'),
            ('MANUAL', 'Manual (via admin/API)'),
            ('BATCH', 'Batch (via management command)'),
        ],
        help_text="How the replacement was triggered"
    )
    
    # Timestamps
    replacement_started_at = models.DateTimeField(auto_now_add=True, help_text="When the replacement process started")
    replacement_completed_at = models.DateTimeField(null=True, blank=True, help_text="When the replacement was completed")
    
    # API operation details
    remove_api_success = models.BooleanField(default=False, help_text="Whether remove_the_showcase_product API call succeeded")
    add_api_success = models.BooleanField(default=False, help_text="Whether add_product_to_showcase API call succeeded")
    
    remove_api_response = models.JSONField(default=dict, blank=True, help_text="Response from remove_the_showcase_product API")
    add_api_response = models.JSONField(default=dict, blank=True, help_text="Response from add_product_to_showcase API")
    
    # Error tracking
    error_message = models.TextField(null=True, blank=True, help_text="Error message if replacement failed")
    retry_count = models.IntegerField(default=0, help_text="Number of retry attempts")
    
    # References to related records
    affiliate_link_record = models.ForeignKey(
        'AffiliateLink',
        on_delete=models.CASCADE,
        related_name='showcase_updates',
        help_text="The affiliate link used for this showcase update"
    )
    
    sample_product_match = models.ForeignKey(
        'SampleProductMatch',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='showcase_updates',
        help_text="The sample product match that triggered this update"
    )
    
    class Meta:
        db_table = 'tiktok_showcase_updates'
        indexes = [
            models.Index(fields=['creator', 'discord_id']),
            models.Index(fields=['product_id', 'replacement_status']),
            models.Index(fields=['replacement_started_at', 'replacement_status']),
            models.Index(fields=['shop_name', 'replacement_status']),
            models.Index(fields=['new_commission_rate', 'commission_improvement']),
            models.Index(fields=['replacement_method', 'replacement_status']),
        ]
        # Prevent duplicate updates for same affiliate link
        unique_together = [['affiliate_link_record', 'replacement_started_at']]
        
    def __str__(self):
        return f"ShowcaseUpdate: {self.creator} - {self.product_name[:50]} ({self.old_commission_rate/100:.2f}% → {self.new_commission_rate/100:.2f}%)"
    
    @property
    def old_commission_percentage(self):
        """Return old commission rate as formatted percentage"""
        if self.old_commission_rate:
            return f"{self.old_commission_rate / 100:.2f}%"
        return "N/A"
    
    @property
    def new_commission_percentage(self):
        """Return new commission rate as formatted percentage"""
        return f"{self.new_commission_rate / 100:.2f}%"
    
    @property
    def commission_improvement_percentage(self):
        """Return commission improvement as formatted percentage"""
        return f"+{self.commission_improvement / 100:.2f}%"
    
    @property
    def is_successful(self):
        """Check if the showcase update was successful"""
        return (
            self.replacement_status == 'COMPLETED' and
            self.remove_api_success and
            self.add_api_success
        )
    
    @property
    def duration_seconds(self):
        """Calculate how long the replacement took"""
        if self.replacement_completed_at and self.replacement_started_at:
            delta = self.replacement_completed_at - self.replacement_started_at
            return delta.total_seconds()
        return None
    
    def mark_as_completed(self):
        """Mark the showcase update as completed"""
        from django.utils import timezone
        self.replacement_status = 'COMPLETED'
        self.replacement_completed_at = timezone.now()
        self.save()
    
    def mark_as_failed(self, error_message: str):
        """Mark the showcase update as failed"""
        self.replacement_status = 'FAILED'
        self.error_message = error_message
        self.save()
    
    def increment_retry(self):
        """Increment the retry count"""
        self.retry_count += 1
        self.save()

    def fetch_and_update_main_image(self):
        """
        Fetch main image from ShowcaseProduct model and update this record.

        Returns:
            bool: True if image was found and updated, False otherwise
        """
        try:
            from .showcase_products import ShowcaseProduct

            # Find the showcase product by discord_id and product_id
            showcase_product = ShowcaseProduct.objects.filter(
                discord_id=self.discord_id,
                product_id=self.product_id
            ).first()

            if showcase_product and showcase_product.main_image:
                self.main_image = showcase_product.main_image
                self.save(update_fields=['main_image'])
                return True

            return False

        except Exception as e:
            # Log error but don't raise - this is not critical
            from core.logger import logger
            logger.warning(f"Failed to fetch main image for ShowcaseUpdate {self.id}: {e}")
            return False

    @property
    def has_main_image(self):
        """Check if this showcase update has a main image"""
        return bool(self.main_image)
