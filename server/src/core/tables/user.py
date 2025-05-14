import uuid
from django.contrib.auth.models import AbstractBaseUser, CustomPermissionsMixin
from django.db import models

from ..managers import UserManager
from ..mixins import CreatedAndUpdatedAtMixin


class User(AbstractBaseUser, CustomPermissionsMixin, CreatedAndUpdatedAtMixin):
    """Custom User models that use email instead of username for login"""

    first_name = models.CharField(max_length=300, null=True, blank=True)
    last_name = models.CharField(max_length=300, null=True, blank=True)
    discord_id = models.CharField(max_length=300, unique=True)
    is_active = models.BooleanField(
        default=False, help_text="Used to activate users through email"
    )
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)

    USERNAME_FIELD = "discord_id"

    objects = UserManager()

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __str__(self):
        return self.discord_id

    class Meta:
        ordering = ["id"]


class AccountActivationToken(CreatedAndUpdatedAtMixin):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    token = models.UUIDField(default=uuid.uuid4, unique=True)

    def __str__(self):
        return f"{self.user.discord_id}"
