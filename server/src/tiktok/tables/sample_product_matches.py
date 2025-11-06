from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin


class SampleProductMatch(CreatedAndUpdatedAtMixin):
    """
    Model to store matches between sample applications and campaign products.
    
    This model is populated daily by matching sample product IDs from new sample 
    applications with product IDs from campaign products. It stores creator information,
    commission rates, and product details for matched products.
    """
    
    # Creator and Discord information
    creator = models.CharField(max_length=200, db_index=True)  # Creator username
    discord_id = models.CharField(max_length=100, db_index=True)  # Discord ID
    
    # Sample application information
    sample_application_id = models.CharField(max_length=100, db_index=True)
    sample_product_id = models.CharField(max_length=100, db_index=True)  # This matches with campaign product_id
    
    # Campaign product information (from matched campaign product)
    campaign_id = models.CharField(max_length=100, db_index=True)
    product_id = models.CharField(max_length=100, db_index=True)  # Same as sample_product_id
    product_name = models.CharField(max_length=1000)
    shop_name = models.CharField(max_length=200, db_index=True)
    
    # Commission rates from sample application
    sample_commission_rate = models.IntegerField(null=True, blank=True)  # From sample application
    sample_commission_rate_percentage = models.CharField(max_length=20, null=True, blank=True)  # Formatted percentage
    
    # Commission rates from campaign product
    campaign_total_commission_rate = models.IntegerField(null=True, blank=True)
    campaign_creator_commission_rate = models.IntegerField(null=True, blank=True)
    campaign_partner_commission_rate = models.IntegerField(null=True, blank=True)
    campaign_open_collaboration_commission_rate = models.IntegerField(null=True, blank=True)
    
    # Product details from campaign product
    category_id = models.CharField(max_length=100, null=True, blank=True, db_index=True)
    category_name = models.CharField(max_length=200, null=True, blank=True)
    review_status = models.CharField(max_length=50, db_index=True)  # PENDING, APPROVED, REJECTED
    is_available = models.BooleanField(default=True, db_index=True)
    
    # Pricing information
    lowest_price_amount = models.CharField(max_length=50, null=True, blank=True)
    lowest_price_currency = models.CharField(max_length=10, null=True, blank=True)
    lowest_price_formatted = models.CharField(max_length=100, null=True, blank=True)  # Formatted price from campaign product
    highest_price_amount = models.CharField(max_length=50, null=True, blank=True)
    highest_price_currency = models.CharField(max_length=10, null=True, blank=True)
    
    # Inventory and sales
    inventory = models.BigIntegerField(null=True, blank=True)
    product_sales = models.BigIntegerField(null=True, blank=True)
    sample_quota = models.IntegerField(null=True, blank=True)
    
    # Status and tracking
    match_status = models.CharField(max_length=50, default='ACTIVE', db_index=True)  # ACTIVE, INACTIVE, EXPIRED
    match_date = models.DateTimeField(auto_now_add=True, db_index=True)  # When the match was created
    last_synced_at = models.DateTimeField(auto_now=True)
    
    # Reference to original records (optional foreign keys)
    sample_application_record = models.ForeignKey(
        'NewSampleApplication', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='product_matches'
    )
    campaign_product_record = models.ForeignKey(
        'CampaignProduct', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='sample_matches'
    )
    
    class Meta:
        db_table = 'tiktok_sample_product_matches'
        # Prevent duplicate matches for same sample application and product
        unique_together = [['sample_application_id', 'product_id']]
        indexes = [
            models.Index(fields=['creator', 'discord_id']),
            models.Index(fields=['sample_product_id', 'product_id']),
            models.Index(fields=['campaign_id', 'match_status']),
            models.Index(fields=['shop_name', 'is_available']),
            models.Index(fields=['match_date', 'match_status']),
            models.Index(fields=['last_synced_at']),
        ]
        
    def __str__(self):
        return f"Match: {self.creator} - {self.product_name[:50]} ({self.sample_product_id})"
    
    @property
    def lowest_price_formatted_display(self):
        """Return formatted lowest price (use stored field if available, otherwise compute)"""
        # Use stored formatted price if available
        if hasattr(self, 'lowest_price_formatted') and self.lowest_price_formatted:
            return self.lowest_price_formatted
        # Fall back to computing from amount and currency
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
    def sample_commission_percentage_calculated(self):
        """Calculate sample commission rate as percentage"""
        if self.sample_commission_rate:
            return f"{self.sample_commission_rate / 100:.2f}%"
        return None
    
    @property
    def campaign_total_commission_percentage(self):
        """Calculate campaign total commission rate as percentage (now uses calculated rate)"""
        if self.campaign_total_commission_rate:
            return f"{self.campaign_total_commission_rate / 100:.2f}%"
        return None

    @property
    def calculated_commission_rate(self):
        """Return the calculated commission rate (stored in campaign_total_commission_rate field)"""
        return self.campaign_total_commission_rate

    @property
    def calculated_commission_percentage(self):
        """Return calculated commission rate as percentage"""
        if self.campaign_total_commission_rate:
            return f"{self.campaign_total_commission_rate / 100:.2f}%"
        return None
    
    @property
    def commission_rate_difference(self):
        """Calculate difference between sample and calculated commission rates"""
        if self.sample_commission_rate and self.campaign_total_commission_rate:
            diff = self.campaign_total_commission_rate - self.sample_commission_rate
            return f"{diff / 100:.2f}%"
        return None
    
    @property
    def is_approved_product(self):
        """Check if the matched product is approved"""
        return self.review_status == 'APPROVED'
    
    @property
    def is_available_product(self):
        """Check if the matched product is available"""
        return self.is_available and self.inventory and self.inventory > 0
    
    @property
    def has_sample_quota(self):
        """Check if product has sample quota available"""
        return self.sample_quota and self.sample_quota > 0
    
    @property
    def match_age_days(self):
        """Calculate how many days ago this match was created"""
        from django.utils import timezone
        if self.match_date:
            delta = timezone.now() - self.match_date
            return delta.days
        return None
