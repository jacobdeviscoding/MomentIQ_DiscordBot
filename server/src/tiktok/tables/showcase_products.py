from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin
from .creator import TTCreator


class ShowcaseProduct(CreatedAndUpdatedAtMixin):
    """
    Model to store TikTok Showcase Product information.
    This stores the products that are currently in a creator's showcase
    along with their commission rates and collaboration details.
    """
    
    creator = models.ForeignKey(
        TTCreator,
        on_delete=models.CASCADE,
        related_name="showcase_products",
        help_text="The TikTok creator who owns this showcase product"
    )
    
    discord_id = models.CharField(
        max_length=100,
        help_text="Discord ID of the creator (for easy reference and searching)"
    )
    
    # Product identification fields
    product_id = models.CharField(
        max_length=100,
        help_text="TikTok product ID"
    )
    
    title = models.CharField(
        max_length=500,
        blank=True,
        help_text="Product title/name"
    )
    
    # Commission and collaboration information
    commission_rate = models.IntegerField(
        blank=True,
        null=True,
        help_text="Commission rate (e.g., 3000 = 30.00%)"
    )
    
    collaboration_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="TikTok collaboration ID if this product is part of a collaboration"
    )
    
    # Additional product details
    image_url = models.URLField(
        blank=True,
        help_text="Product image URL"
    )
    
    price = models.CharField(
        max_length=50,
        blank=True,
        help_text="Product price as string (e.g., '$19.99')"
    )
    
    status = models.CharField(
        max_length=50,
        blank=True,
        help_text="Product status in showcase"
    )
    
    shop_name = models.CharField(
        max_length=255,
        blank=True,
        help_text="Name of the shop selling this product"
    )
    
    shop_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="TikTok shop ID"
    )
    
    # Sync metadata
    last_synced_at = models.DateTimeField(
        auto_now=True,
        help_text="When this showcase product was last synced from TikTok API"
    )
    
    sync_run_id = models.CharField(
        max_length=50,
        blank=True,
        help_text="ID of the sync run that created/updated this record"
    )
    
    class Meta:
        # Ensure unique combination of creator and product
        unique_together = ['creator', 'product_id']
        indexes = [
            models.Index(fields=['discord_id']),
            models.Index(fields=['product_id']),
            models.Index(fields=['creator', 'product_id']),
            models.Index(fields=['discord_id', 'product_id']),
        ]
    
    def __str__(self):
        return f"ShowcaseProduct(creator={self.creator.username}, product_id={self.product_id}, title={self.title[:50]})"
    
    @property
    def commission_rate_percentage(self):
        """
        Convert commission rate from integer to percentage format.
        E.g., 3000 -> 30.00
        """
        if self.commission_rate is not None:
            return self.commission_rate / 100.0
        return None
