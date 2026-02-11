from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin
from core.models import User


class TTCreator(CreatedAndUpdatedAtMixin):
    class Region(models.TextChoices):
        US = "us"

    username = models.CharField(max_length=255, null=True, blank=True)
    discord_username = models.CharField(max_length=255, null=True, blank=True, help_text="Discord username fetched from Discord API")
    access_token = models.CharField(max_length=255)
    refresh_token = models.CharField(max_length=255, null=True, blank=True)
    access_expiry_time = models.DateTimeField(null=True, blank=True)
    refresh_expiry_time = models.DateTimeField(null=True, blank=True)
    avatar_url = models.TextField(null=True, blank=True)
    region = models.CharField(max_length=10, choices=Region.choices, default=Region.US)
    creator_user_id = models.CharField(max_length=255, null=True, blank=True,
        help_text="Creator User ID from Creator Profile API (used for Creator API calls)")
    open_id = models.CharField(max_length=255, null=True, blank=True,
        help_text="TikTok Open ID from token exchange response (used for auth status checks)")
    display_name = models.CharField(max_length=255, null=True, blank=True,
        help_text="TikTok display name from user.info.basic API")
    discord_id = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="tiktok_creator"
    )

    # Per-creator metrics (updated daily from showcase updates)
    products_substituted = models.IntegerField(
        default=0,
        help_text="Total number of products substituted with higher commission rates"
    )
    gmv_generated = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
        help_text="Total GMV (Gross Merchandise Value) generated from showcase updates"
    )

    # Metrics metadata
    metrics_last_updated = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the metrics were last updated"
    )

    def __str__(self):
        username = self.username or "None"
        creator_id = self.creator_user_id or "NoID"
        return f"{username}-{creator_id}"


class SellerAuthInfo(CreatedAndUpdatedAtMixin):
    """
    Model to store TikTok Seller authentication information.
    """

    access_token = models.CharField(max_length=255)
    refresh_token = models.CharField(max_length=255, null=True, blank=True)
    access_expiry_time = models.DateTimeField(null=True, blank=True)
    refresh_expiry_time = models.DateTimeField(null=True, blank=True)
    shop_id = models.CharField(max_length=255, null=True, blank=True)
    shop_name = models.CharField(max_length=255, null=True, blank=True)
    shop_cipher = models.CharField(max_length=255, null=True, blank=True)

    def __str__(self):
        return f"SellerAuthInfo-{self.shop_name or self.shop_id}"


class PartnerAuthInfo(CreatedAndUpdatedAtMixin):
    """
    Model to store TikTok Partner authentication information.
    """

    # discord_id = models.OneToOneField(
    #     User, on_delete=models.CASCADE, related_name="tiktok_partner_auth",
    #     null=True, blank=True
    # )
    access_token = models.CharField(max_length=2000)
    refresh_token = models.CharField(max_length=2000, null=True, blank=True)
    access_expiry_time = models.DateTimeField(null=True, blank=True)
    refresh_expiry_time = models.DateTimeField(null=True, blank=True)
    shop_id = models.CharField(max_length=255, unique=True)
    shop_name = models.CharField(max_length=255, null=True, blank=True)
    shop_cipher = models.CharField(max_length=255, null=True, blank=True)

    def __str__(self):
        return f"PartnerAuthInfo-{self.shop_name or self.shop_id}"
