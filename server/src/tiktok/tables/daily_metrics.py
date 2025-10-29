"""
Daily Metrics model for tracking historical system metrics.
"""

from django.db import models
from django.utils import timezone
from decimal import Decimal
from core.mixins import CreatedAndUpdatedAtMixin


class DailyMetric(CreatedAndUpdatedAtMixin):
    """
    Model to store daily snapshots of key system metrics for historical tracking.
    
    This table captures daily metrics to track growth over time:
    - Total Creators: Count of TTCreator records
    - Total Products Substituted: Cumulative count of ShowcaseUpdate records
    - Total Products in System: Count of CampaignProduct records
    - Average Products Per Creator: Total Products Substituted / Total Creators
    - GMV Generated: Sum of all lowest_price_formatted values from SampleProductMatch
    """
    
    # Date for this metric snapshot (unique per day)
    metric_date = models.DateField(
        unique=True,
        default=timezone.now,
        help_text="Date for this daily metric snapshot"
    )
    
    # Core Metrics
    total_creators = models.IntegerField(
        default=0,
        help_text="Total number of creators in TTCreator table"
    )
    
    total_products_substituted = models.IntegerField(
        default=0,
        help_text="Cumulative total of products substituted (ShowcaseUpdate count)"
    )
    
    total_products_in_system = models.IntegerField(
        default=0,
        help_text="Total number of products in CampaignProduct table"
    )
    
    avg_products_per_creator = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Average products per creator (Total Products Substituted / Total Creators)"
    )
    
    gmv_generated = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Gross Merchandise Value - sum of all product prices from matched products"
    )
    
    # Additional tracking fields
    gmv_currency = models.CharField(
        max_length=10,
        default='USD',
        help_text="Currency for GMV calculation"
    )
    
    # Growth metrics (calculated from previous day)
    creators_growth = models.IntegerField(
        null=True,
        blank=True,
        help_text="Change in creators from previous day"
    )
    
    products_substituted_growth = models.IntegerField(
        null=True,
        blank=True,
        help_text="New products substituted since previous day"
    )
    
    products_in_system_growth = models.IntegerField(
        null=True,
        blank=True,
        help_text="Change in total products from previous day"
    )
    
    gmv_growth = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Change in GMV from previous day"
    )
    
    # Metadata
    collection_status = models.CharField(
        max_length=20,
        choices=[
            ('SUCCESS', 'Success'),
            ('PARTIAL', 'Partial Success'),
            ('FAILED', 'Failed'),
        ],
        default='SUCCESS',
        help_text="Status of the daily metric collection"
    )
    
    collection_notes = models.TextField(
        blank=True,
        null=True,
        help_text="Notes about the metric collection process"
    )
    
    class Meta:
        db_table = 'tiktok_daily_metrics'
        ordering = ['-metric_date']
        verbose_name = 'Daily Metric'
        verbose_name_plural = 'Daily Metrics'
        indexes = [
            models.Index(fields=['metric_date']),
            models.Index(fields=['collection_status']),
        ]
    
    def __str__(self):
        return f"Daily Metrics - {self.metric_date}"
    
    @property
    def creators_growth_percentage(self):
        """Calculate percentage growth in creators."""
        if self.creators_growth and self.total_creators > 0:
            previous_total = self.total_creators - self.creators_growth
            if previous_total > 0:
                return (self.creators_growth / previous_total) * 100
        return 0
    
    @property
    def gmv_growth_percentage(self):
        """Calculate percentage growth in GMV."""
        if self.gmv_growth and self.gmv_generated > 0:
            previous_gmv = self.gmv_generated - self.gmv_growth
            if previous_gmv > 0:
                return float((self.gmv_growth / previous_gmv) * 100)
        return 0
    
    @property
    def gmv_formatted(self):
        """Return formatted GMV with currency."""
        return f"{self.gmv_currency} {self.gmv_generated:,.2f}"
    
    @property
    def is_latest(self):
        """Check if this is the latest metric record."""
        latest = DailyMetric.objects.order_by('-metric_date').first()
        return latest and latest.id == self.id
