import random
import string
from django.db import models
from django.utils import timezone
from datetime import timedelta
from core.mixins import CreatedAndUpdatedAtMixin


class AuthSession(CreatedAndUpdatedAtMixin):
    """
    Model to store temporary auth sessions with unique 5-digit codes.
    Used for platform-agnostic TikTok authorization.
    """
    
    class Platform(models.TextChoices):
        DISCORD = "discord", "Discord"
        TELEGRAM = "telegram", "Telegram"
        WEB = "web", "Web"
        OTHER = "other", "Other"
    
    code = models.CharField(max_length=10, unique=True, db_index=True)
    platform = models.CharField(
        max_length=20, 
        choices=Platform.choices, 
        default=Platform.OTHER
    )
    platform_user_id = models.CharField(
        max_length=100, 
        null=True, 
        blank=True,
        help_text="User ID from the platform (e.g., Discord ID)"
    )
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)
    
    # Link to TTCreator after successful auth
    creator = models.ForeignKey(
        'tiktok.TTCreator',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='auth_sessions'
    )

    # Discord invite code for auto-linking
    discord_invite_code = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        help_text="Unique Discord invite code for auto-linking"
    )

    # Referrer tracking for referral campaign
    referrer_creator_user_id = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        db_index=True,
        help_text="Creator user ID of the referrer (for referral tracking)"
    )
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"AuthSession-{self.code} ({self.platform})"
    
    @property
    def is_expired(self):
        return timezone.now() > self.expires_at
    
    @property
    def is_valid(self):
        """Check if session is valid (not expired and not used)."""
        return not self.is_expired and not self.used
    
    def mark_as_used(self, creator=None):
        """Mark the session as used."""
        self.used = True
        self.used_at = timezone.now()
        if creator:
            self.creator = creator
        self.save()
    
    @classmethod
    def generate_unique_code(cls, length=5):
        """Generate a unique alphanumeric code."""
        # Use uppercase letters and digits, excluding confusing chars (0, O, I, 1, L)
        chars = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'
        
        for _ in range(100):  # Max attempts
            code = ''.join(random.choices(chars, k=length))
            if not cls.objects.filter(code=code).exists():
                return code
        
        # Fallback: add timestamp suffix
        code = ''.join(random.choices(chars, k=length))
        return f"{code}{int(timezone.now().timestamp()) % 1000}"
    
    @classmethod
    def create_session(cls, platform='other', platform_user_id=None, expiry_minutes=30, referrer_creator_user_id=None):
        """Create a new auth session with unique code."""
        code = cls.generate_unique_code()
        expires_at = timezone.now() + timedelta(minutes=expiry_minutes)

        return cls.objects.create(
            code=code,
            platform=platform,
            platform_user_id=platform_user_id,
            expires_at=expires_at,
            referrer_creator_user_id=referrer_creator_user_id
        )
    
    @classmethod
    def get_valid_session(cls, code):
        """Get a valid (not expired, not used) session by code."""
        try:
            session = cls.objects.get(code=code.upper())
            if session.is_valid:
                return session
            return None
        except cls.DoesNotExist:
            return None
    
    @classmethod
    def cleanup_expired(cls):
        """Delete expired sessions older than 24 hours."""
        cutoff = timezone.now() - timedelta(hours=24)
        deleted, _ = cls.objects.filter(expires_at__lt=cutoff).delete()
        return deleted

