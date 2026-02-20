from django.db import models
from django.utils import timezone
from core.mixins import CreatedAndUpdatedAtMixin


class CreatorReferral(CreatedAndUpdatedAtMixin):
    """
    Model to track creator referrals.
    When a creator shares their referral link and another creator signs up,
    a referral record is created to track this relationship.
    """
    
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"  # Auth started but not completed
        COMPLETED = "completed", "Completed"  # Auth completed, creator linked
        EXPIRED = "expired", "Expired"  # Auth session expired without completion
    
    # The creator who shared the referral link
    referrer = models.ForeignKey(
        'tiktok.TTCreator',
        on_delete=models.CASCADE,
        related_name='referrals_made',
        help_text="The creator who shared the referral link"
    )
    
    # The creator who signed up via the referral link
    referred = models.ForeignKey(
        'tiktok.TTCreator',
        on_delete=models.CASCADE,
        related_name='referred_by',
        null=True,
        blank=True,
        help_text="The creator who signed up via the referral link"
    )
    
    # The auth session that was used for this referral
    auth_session = models.ForeignKey(
        'tiktok.AuthSession',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='referral',
        help_text="The auth session used for this referral"
    )
    
    # Status of the referral
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    # When the referral was completed (auth finished)
    completed_at = models.DateTimeField(null=True, blank=True)

    # When the referral expired (if auth session expired)
    expired_at = models.DateTimeField(null=True, blank=True)

    # Referrer's creator_user_id for tracking (in case creator is deleted)
    referrer_creator_user_id = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Creator user ID of the referrer (for tracking)"
    )
    
    # Referred's creator_user_id (populated when auth completes)
    referred_creator_user_id = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        db_index=True,
        help_text="Creator user ID of the referred creator"
    )
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['referrer', 'status']),
            models.Index(fields=['referrer_creator_user_id']),
            models.Index(fields=['status', 'created_at']),
        ]
    
    def __str__(self):
        referred_name = self.referred.username if self.referred else "Pending"
        return f"Referral: {self.referrer.username} -> {referred_name} ({self.status})"
    
    def mark_completed(self, referred_creator):
        """Mark this referral as completed when the referred creator finishes auth."""
        self.referred = referred_creator
        self.referred_creator_user_id = referred_creator.creator_user_id
        self.status = self.Status.COMPLETED
        self.completed_at = timezone.now()
        self.save()
    
    def mark_expired(self):
        """Mark this referral as expired."""
        self.status = self.Status.EXPIRED
        self.expired_at = timezone.now()
        self.save()
    
    @classmethod
    def create_pending_referral(cls, referrer, auth_session):
        """Create a pending referral when auth starts with a referral code."""
        return cls.objects.create(
            referrer=referrer,
            auth_session=auth_session,
            referrer_creator_user_id=referrer.creator_user_id,
            status=cls.Status.PENDING
        )
    
    @classmethod
    def get_referrer_stats(cls, referrer):
        """Get referral statistics for a creator."""
        from django.db.models import Count
        
        stats = cls.objects.filter(referrer=referrer).aggregate(
            total=Count('id'),
            completed=Count('id', filter=models.Q(status=cls.Status.COMPLETED)),
            pending=Count('id', filter=models.Q(status=cls.Status.PENDING)),
            expired=Count('id', filter=models.Q(status=cls.Status.EXPIRED)),
        )
        return stats

