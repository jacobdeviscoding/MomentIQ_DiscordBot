from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin


class TimeoutCampaign(CreatedAndUpdatedAtMixin):
    """
    Model to track campaigns that experience timeout errors during product sync.
    
    This helps identify problematic campaigns that need special handling
    and allows for targeted retry strategies.
    """
    
    # Campaign identification
    campaign_id = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Campaign ID that experienced timeout"
    )
    
    # Campaign basic info (cached for quick reference)
    campaign_name = models.CharField(
        max_length=500,
        null=True,
        blank=True,
        help_text="Campaign name (cached from campaign data)"
    )
    
    # Timeout details
    timeout_type = models.CharField(
        max_length=50,
        choices=[
            ('FIRST_PAGE', 'First page timeout (504)'),
            ('PAGINATION', 'Pagination timeout (504)'),
            ('CONNECTION', 'Connection timeout'),
            ('READ_TIMEOUT', 'Read timeout'),
        ],
        help_text="Type of timeout error"
    )
    
    page_number = models.IntegerField(
        null=True,
        blank=True,
        help_text="Page number where timeout occurred (if applicable)"
    )
    
    page_size = models.IntegerField(
        null=True,
        blank=True,
        help_text="Page size when timeout occurred"
    )
    
    products_retrieved = models.IntegerField(
        default=0,
        help_text="Number of products successfully retrieved before timeout"
    )
    
    # Error details
    error_message = models.TextField(
        help_text="Full error message from the timeout"
    )
    
    http_status_code = models.IntegerField(
        null=True,
        blank=True,
        help_text="HTTP status code (e.g., 504)"
    )
    
    # Tracking and statistics
    failure_count = models.IntegerField(
        default=1,
        help_text="Number of times this campaign has timed out"
    )
    
    last_timeout_at = models.DateTimeField(
        auto_now=True,
        help_text="When the most recent timeout occurred"
    )
    
    first_timeout_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the first timeout occurred"
    )
    
    # Success tracking
    last_successful_sync_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this campaign was last successfully synced"
    )
    
    last_successful_product_count = models.IntegerField(
        null=True,
        blank=True,
        help_text="Number of products in last successful sync"
    )
    
    # Status and resolution
    status = models.CharField(
        max_length=50,
        choices=[
            ('ACTIVE', 'Active (still experiencing timeouts)'),
            ('RESOLVED', 'Resolved (recent successful sync)'),
            ('BLACKLISTED', 'Blacklisted (too many failures)'),
            ('INVESTIGATING', 'Under investigation'),
        ],
        default='ACTIVE',
        help_text="Current status of this timeout campaign"
    )
    
    # Additional context
    campaign_type = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Type of campaign (e.g., EXCLUSIVE_TIKTOK_SHOP)"
    )
    
    estimated_product_count = models.IntegerField(
        null=True,
        blank=True,
        help_text="Estimated total products in campaign (if known)"
    )
    
    # Notes for manual tracking
    notes = models.TextField(
        null=True,
        blank=True,
        help_text="Manual notes about this timeout campaign"
    )
    
    class Meta:
        db_table = 'tiktok_timeout_campaigns'
        unique_together = [['campaign_id']]  # One record per campaign
        ordering = ['-last_timeout_at', '-failure_count']
        indexes = [
            models.Index(fields=['campaign_id']),
            models.Index(fields=['status', 'failure_count']),
            models.Index(fields=['timeout_type', 'last_timeout_at']),
            models.Index(fields=['campaign_type', 'status']),
        ]
    
    def __str__(self):
        return f"TimeoutCampaign-{self.campaign_id} ({self.failure_count} failures)"
    
    def increment_failure(self, error_message: str, timeout_type: str = 'PAGINATION', 
                         page_number: int = None, page_size: int = None, 
                         products_retrieved: int = 0, http_status_code: int = None):
        """Increment failure count and update timeout details"""
        self.failure_count += 1
        self.error_message = error_message
        self.timeout_type = timeout_type
        self.page_number = page_number
        self.page_size = page_size
        self.products_retrieved = products_retrieved
        self.http_status_code = http_status_code
        
        # Auto-blacklist after too many failures
        if self.failure_count >= 5:
            self.status = 'BLACKLISTED'
        
        self.save()
    
    def mark_successful(self, product_count: int):
        """Mark campaign as successfully synced"""
        from django.utils import timezone
        self.last_successful_sync_at = timezone.now()
        self.last_successful_product_count = product_count
        self.status = 'RESOLVED'
        self.save()
    
    @property
    def days_since_first_timeout(self):
        """Calculate days since first timeout"""
        from django.utils import timezone
        if self.first_timeout_at:
            delta = timezone.now() - self.first_timeout_at
            return delta.days
        return 0
    
    @property
    def is_problematic(self):
        """Check if campaign should be considered problematic"""
        return self.failure_count >= 3 or self.status == 'BLACKLISTED'
