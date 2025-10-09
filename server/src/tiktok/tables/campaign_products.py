from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin


class CampaignProduct(CreatedAndUpdatedAtMixin):
    """
    Model to store TikTok campaign products from the Partner API.
    
    This model stores all product information for each campaign,
    including pricing, inventory, commission rates, and complete raw data.
    """
    
    # Primary identifiers
    product_id = models.CharField(max_length=100, db_index=True)
    campaign_id = models.CharField(max_length=100, db_index=True)
    
    # Product basic information
    name = models.CharField(max_length=1000)
    shop_name = models.CharField(max_length=200, db_index=True)
    main_image_url = models.URLField(max_length=2000, null=True, blank=True)
    product_description = models.TextField(null=True, blank=True)
    
    # Category information
    category_id = models.CharField(max_length=100, null=True, blank=True, db_index=True)
    category_name = models.CharField(max_length=200, null=True, blank=True)
    
    # Status and availability
    review_status = models.CharField(max_length=50, db_index=True)  # PENDING, APPROVED, REJECTED
    is_available = models.BooleanField(default=True, db_index=True)
    
    # Pricing information (stored as strings to preserve exact values)
    lowest_price_amount = models.CharField(max_length=50, null=True, blank=True)
    lowest_price_currency = models.CharField(max_length=10, null=True, blank=True)
    highest_price_amount = models.CharField(max_length=50, null=True, blank=True)
    highest_price_currency = models.CharField(max_length=10, null=True, blank=True)
    
    # Inventory and sales
    inventory = models.BigIntegerField(null=True, blank=True)
    product_sales = models.BigIntegerField(null=True, blank=True)
    sample_quota = models.IntegerField(null=True, blank=True)
    
    # Commission rates (stored as integers, e.g., 2200 = 22.00%)
    total_commission_rate = models.IntegerField(null=True, blank=True)
    creator_commission_rate = models.IntegerField(null=True, blank=True)
    partner_commission_rate = models.IntegerField(null=True, blank=True)
    open_collaboration_commission_rate = models.IntegerField(null=True, blank=True)
    
    # SKU information (stored as JSON for flexibility)
    sku_information_list = models.JSONField(null=True, blank=True)
    
    # Complete raw data from TikTok API
    raw_data = models.JSONField(null=True, blank=True)
    
    # Sync tracking
    last_synced_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tiktok_campaign_products'
        # Composite unique constraint to prevent duplicates
        unique_together = [['product_id', 'campaign_id']]
        indexes = [
            models.Index(fields=['product_id', 'campaign_id']),
            models.Index(fields=['campaign_id', 'review_status']),
            models.Index(fields=['shop_name', 'is_available']),
            models.Index(fields=['category_id', 'review_status']),
            models.Index(fields=['last_synced_at']),
        ]
        
    def __str__(self):
        return f"Product {self.product_id} in Campaign {self.campaign_id} - {self.name[:50]}"
    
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
    def commission_rate_percentage(self):
        """Return total commission rate as percentage (e.g., 22.00%)"""
        if self.total_commission_rate:
            return f"{self.total_commission_rate / 100:.2f}%"
        return None
    
    @property
    def is_pending_review(self):
        """Check if product is pending review"""
        return self.review_status == 'PENDING'
    
    @property
    def is_approved(self):
        """Check if product is approved"""
        return self.review_status == 'APPROVED'
    
    @property
    def is_rejected(self):
        """Check if product is rejected"""
        return self.review_status == 'REJECTED'
    
    @property
    def has_inventory(self):
        """Check if product has inventory available"""
        return self.inventory and self.inventory > 0
    
    @property
    def sku_count(self):
        """Return number of SKUs for this product"""
        if self.sku_information_list and isinstance(self.sku_information_list, list):
            return len(self.sku_information_list)
        return 0
