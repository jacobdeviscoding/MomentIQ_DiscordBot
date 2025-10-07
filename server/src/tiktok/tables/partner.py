from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin
from core.models import User


class PartnerInfo(CreatedAndUpdatedAtMixin):
    """
    Model to store TikTok Partner information including category assets.

    Note: discord_id can be null for global partner information that's not
    tied to a specific user.
    """

    discord_id = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="tiktok_partner",
        null=True, blank=True
    )
    
    def __str__(self):
        if self.discord_id:
            return f"PartnerInfo-{self.discord_id.discord_id}"
        else:
            return "PartnerInfo-Global"


class CategoryAsset(CreatedAndUpdatedAtMixin):
    """
    Model to store TikTok Category Assets information.
    """
    
    partner_info = models.ForeignKey(
        PartnerInfo, 
        on_delete=models.CASCADE, 
        related_name="category_assets"
    )
    cipher = models.CharField(
        max_length=255,
        help_text="Category asset cipher"
    )
    target_market = models.CharField(
        max_length=10,
        help_text="Target market (e.g., 'US')"
    )
    category_id = models.IntegerField(
        help_text="Category ID"
    )
    category_name = models.CharField(
        max_length=255,
        help_text="Category name"
    )
    
    class Meta:
        unique_together = ['partner_info', 'cipher']
    
    def __str__(self):
        return f"CategoryAsset-{self.category_name}-{self.target_market}"
