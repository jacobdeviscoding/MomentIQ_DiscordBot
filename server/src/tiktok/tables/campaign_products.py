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

    # Calculated commission rate using custom formula
    calculated_commission_rate = models.IntegerField(
        null=True,
        blank=True,
        help_text="Calculated commission rate using formula: FLOOR(open_collab_rate + (partner_rate - open_collab_rate) * 0.50) - 50% split"
    )

    # Affiliate link for this product
    affiliate_link = models.TextField(
        null=True,
        blank=True,
        help_text="Generated affiliate link URL for this product"
    )
    affiliate_link_generated_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the affiliate link was generated"
    )
    affiliate_link_error = models.TextField(
        null=True,
        blank=True,
        help_text="Error message if affiliate link generation failed"
    )
    affiliate_link_failed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the affiliate link generation failed"
    )

    # GMV tracking fields
    current_month_gmv = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="GMV for the current month"
    )
    current_month_gmv_currency = models.CharField(
        max_length=10,
        null=True,
        blank=True,
        help_text="Currency of current month GMV"
    )
    previous_month_gmv = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="GMV for the previous month"
    )
    previous_month_gmv_currency = models.CharField(
        max_length=10,
        null=True,
        blank=True,
        help_text="Currency of previous month GMV"
    )
    monthly_gmv_growth_percentage = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Monthly GMV growth percentage ((current - previous) / previous * 100)"
    )
    gmv_last_updated_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When GMV data was last updated"
    )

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
            models.Index(fields=['affiliate_link_generated_at']),  # For finding products without links
            models.Index(fields=['gmv_last_updated_at']),  # For finding products needing GMV update
            models.Index(fields=['monthly_gmv_growth_percentage']),  # For sorting by growth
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
        """Return calculated commission rate as percentage (e.g., 19.00%)"""
        if self.calculated_commission_rate:
            return f"{self.calculated_commission_rate / 100:.2f}%"
        return None

    @property
    def commission_rates_display(self):
        """Return open collaboration / partner commission rates display (e.g., 15/20)"""
        if self.open_collaboration_commission_rate and self.partner_commission_rate:
            open_rate = self.open_collaboration_commission_rate / 100
            partner_rate = self.partner_commission_rate / 100
            return f"{open_rate:.0f}/{partner_rate:.0f}"
        return None

    def calculate_commission_rate(self, multiplier: float = 0.50) -> int:
        """
        Calculate commission rate using the formula:
        FLOOR(open_collab_rate + (partner_rate - open_collab_rate) * multiplier)

        Args:
            multiplier: The multiplier constant (default: 0.50) - 50% split to creator

        Returns:
            Calculated commission rate as integer (e.g., 1700 = 17.00%)

        Example:
            open_collaboration_commission_rate = 1500 (15%)
            partner_commission_rate = 2000 (20%)
            Result: 15 + (20-15)*0.50 = 17.5 → floor to 17 → return 1700
            MomentIQ gets: 20 - 17 = 3%
        """
        import math

        if not self.open_collaboration_commission_rate or not self.partner_commission_rate:
            return None

        # Convert to percentage values
        open_rate = self.open_collaboration_commission_rate / 100  # 15.00
        partner_rate = self.partner_commission_rate / 100  # 20.00

        # If open collaboration rate is bigger than or equal to partner rate, use partner rate
        if open_rate >= partner_rate:
            return self.partner_commission_rate

        # Apply the formula: open + (partner - open) * multiplier
        calculated_rate = open_rate + (partner_rate - open_rate) * multiplier

        # Round DOWN (floor) and convert back to integer format - MomentIQ gets the rounded up portion
        rounded_rate = math.floor(calculated_rate)

        # Ensure calculated rate is at least open_collab rate and doesn't exceed partner rate
        rounded_rate = max(open_rate, min(partner_rate, rounded_rate))

        return int(rounded_rate * 100)  # Convert back to integer format (17 → 1700)
    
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

    @property
    def gmv_growth_display(self):
        """Return formatted GMV growth percentage with indicator"""
        if self.monthly_gmv_growth_percentage is not None:
            growth = float(self.monthly_gmv_growth_percentage)
            if growth > 0:
                return f"🔺 +{growth:.2f}%"
            elif growth < 0:
                return f"🔻 {growth:.2f}%"
            else:
                return "➡️ 0.00%"
        return None

    @property
    def current_month_gmv_formatted(self):
        """Return formatted current month GMV"""
        if self.current_month_gmv is not None:
            currency = self.current_month_gmv_currency or "USD"
            return f"{currency} {self.current_month_gmv:,.2f}"
        return None

    @property
    def previous_month_gmv_formatted(self):
        """Return formatted previous month GMV"""
        if self.previous_month_gmv is not None:
            currency = self.previous_month_gmv_currency or "USD"
            return f"{currency} {self.previous_month_gmv:,.2f}"
        return None

    def calculate_gmv_growth(self):
        """
        Calculate GMV growth percentage from current and previous month GMV.
        Formula: (current - previous) / previous * 100

        Returns:
            Decimal: Growth percentage (can be negative)
            None: If previous month GMV is 0 or None
        """
        from decimal import Decimal

        if self.current_month_gmv is None or self.previous_month_gmv is None:
            return None

        if self.previous_month_gmv == 0:
            # If previous month was 0 but current is > 0, it's infinite growth
            # Return None or a large number based on your preference
            if self.current_month_gmv > 0:
                return Decimal('999.99')  # Cap at 999.99% for display
            return Decimal('0.00')

        growth = ((self.current_month_gmv - self.previous_month_gmv) / self.previous_month_gmv) * 100
        return round(growth, 2)
