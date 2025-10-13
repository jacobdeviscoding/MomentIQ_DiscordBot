from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin


class AffiliateLink(CreatedAndUpdatedAtMixin):
    """
    Model to store generated TikTok affiliate partner campaign product links.
    
    These links are generated when campaign commission rates are higher than
    sample commission rates, using the higher commission rate for better earnings.
    """
    
    # Product and campaign identification
    product_id = models.CharField(max_length=100, db_index=True)
    campaign_id = models.CharField(max_length=100, db_index=True)
    
    # Creator information
    creator = models.CharField(max_length=200, db_index=True)  # Creator username
    discord_id = models.CharField(max_length=100, db_index=True)  # Discord ID
    
    # Commission rates
    sample_commission_rate = models.IntegerField(null=True, blank=True)  # Original sample rate
    campaign_commission_rate = models.IntegerField(null=True, blank=True)  # Campaign rate used
    used_commission_rate = models.IntegerField()  # The higher rate that was used
    
    # Generated link information
    affiliate_link = models.TextField()  # The generated affiliate link
    link_id = models.CharField(max_length=200, null=True, blank=True)  # Link ID from TikTok response
    
    # Product details (copied from match for convenience)
    product_name = models.CharField(max_length=1000)
    shop_name = models.CharField(max_length=200, db_index=True)
    category_name = models.CharField(max_length=200, null=True, blank=True)
    
    # Pricing information
    lowest_price_amount = models.CharField(max_length=50, null=True, blank=True)
    lowest_price_currency = models.CharField(max_length=10, null=True, blank=True)
    highest_price_amount = models.CharField(max_length=50, null=True, blank=True)
    highest_price_currency = models.CharField(max_length=10, null=True, blank=True)
    
    # Link status and metadata
    link_status = models.CharField(max_length=50, default='ACTIVE', db_index=True)  # ACTIVE, INACTIVE, EXPIRED
    generated_at = models.DateTimeField(auto_now_add=True, db_index=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    usage_count = models.IntegerField(default=0)

    # Showcase integration tracking (temporarily added back to match database schema)
    used_in_showcase = models.BooleanField(default=False, help_text="Whether this link has been used to replace a showcase product")
    showcase_updated_at = models.DateTimeField(null=True, blank=True, help_text="When the showcase was updated with this link")
    
    # References to related records
    sample_product_match = models.ForeignKey(
        'SampleProductMatch',
        on_delete=models.CASCADE,
        related_name='affiliate_links',
        help_text="The sample product match that triggered this link generation",
        null=True,
        blank=True
    )
    
    # Raw API response for debugging
    raw_api_response = models.JSONField(null=True, blank=True)
    
    class Meta:
        db_table = 'tiktok_affiliate_links'
        # Prevent duplicate links for same product/creator combination
        unique_together = [['product_id', 'creator', 'campaign_id']]
        indexes = [
            models.Index(fields=['creator', 'discord_id']),
            models.Index(fields=['product_id', 'campaign_id']),
            models.Index(fields=['shop_name', 'link_status']),
            models.Index(fields=['generated_at', 'link_status']),
            models.Index(fields=['used_commission_rate']),
            models.Index(fields=['last_used_at']),
        ]
        
    def __str__(self):
        return f"Affiliate Link: {self.creator} - {self.product_name[:50]} ({self.used_commission_rate/100:.2f}%)"
    
    @property
    def sample_commission_percentage(self):
        """Return sample commission rate as percentage"""
        if self.sample_commission_rate:
            return f"{self.sample_commission_rate / 100:.2f}%"
        return None
    
    @property
    def campaign_commission_percentage(self):
        """Return campaign commission rate as percentage"""
        if self.campaign_commission_rate:
            return f"{self.campaign_commission_rate / 100:.2f}%"
        return None
    
    @property
    def used_commission_percentage(self):
        """Return used commission rate as percentage"""
        if self.used_commission_rate:
            return f"{self.used_commission_rate / 100:.2f}%"
        return None
    
    @property
    def commission_improvement(self):
        """Calculate how much better the used rate is vs sample rate"""
        if self.sample_commission_rate and self.used_commission_rate:
            diff = self.used_commission_rate - self.sample_commission_rate
            return f"+{diff / 100:.2f}%"
        return None
    
    @property
    def lowest_price_formatted(self):
        """Return formatted lowest price"""
        if self.lowest_price_amount and self.lowest_price_currency:
            return f"{self.lowest_price_currency} {self.lowest_price_amount}"
        return None
    
    @property
    def highest_price_formatted(self):
        """Return formatted highest price"""
        if self.highest_price_amount and self.highest_price_currency:
            return f"{self.highest_price_currency} {self.highest_price_amount}"
        return None
    
    @property
    def is_active(self):
        """Check if link is active"""
        return self.link_status == 'ACTIVE'
    
    @property
    def days_since_generated(self):
        """Calculate days since link was generated"""
        from django.utils import timezone
        if self.generated_at:
            delta = timezone.now() - self.generated_at
            return delta.days
        return None
    
    @property
    def days_since_last_used(self):
        """Calculate days since link was last used"""
        from django.utils import timezone
        if self.last_used_at:
            delta = timezone.now() - self.last_used_at
            return delta.days
        return None
    
    def mark_as_used(self):
        """Mark the link as used and increment usage count"""
        from django.utils import timezone
        self.last_used_at = timezone.now()
        self.usage_count += 1
        self.save(update_fields=['last_used_at', 'usage_count'])
    
    def deactivate(self):
        """Deactivate the link"""
        self.link_status = 'INACTIVE'
        self.save(update_fields=['link_status'])
    
    def reactivate(self):
        """Reactivate the link"""
        self.link_status = 'ACTIVE'
        self.save(update_fields=['link_status'])
