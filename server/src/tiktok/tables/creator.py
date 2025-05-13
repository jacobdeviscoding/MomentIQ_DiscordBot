from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin
from core.models import User


class TTCreatorAuth(CreatedAndUpdatedAtMixin):
    auth_code = models.CharField(max_length=255)


class TTCreator(CreatedAndUpdatedAtMixin):
    class Region(models.TextChoices):
        US = "us"

    username = models.CharField(max_length=255, null=True, blank=True)
    access_token = models.CharField(max_length=255)
    refresh_token = models.CharField(max_length=255, null=True, blank=True)
    access_expiry_time = models.DateTimeField(null=True, blank=True)
    refresh_expiry_time = models.DateTimeField(null=True, blank=True)
    avatar_url = models.TextField(null=True, blank=True)
    region = models.CharField(max_length=10, choices=Region.choices, default=Region.US)
    creator_user_id = models.CharField(max_length=255, null=True, blank=True)
    discord_id = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="tiktok_creator"
    )

    def __str__(self):
        return f"{self.username}-{self.creator_user_id}"
