from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin


class Campaign(CreatedAndUpdatedAtMixin):
    """
    Model to store TikTok campaign data from the Partner API.
    """
    
    # Campaign identification
    campaign_id = models.CharField(
        max_length=100, 
        unique=True,
        help_text="Unique campaign ID from TikTok API"
    )
    
    # Campaign basic info
    name = models.CharField(
        max_length=500,
        help_text="Campaign name"
    )
    
    status = models.CharField(
        max_length=50,
        help_text="Campaign status (READY, UPCOMING, ONGOING, CLOSED)"
    )
    
    # Time fields (stored as Unix timestamps)
    registration_start_time = models.BigIntegerField(
        null=True, 
        blank=True,
        help_text="Registration start time as Unix timestamp"
    )
    
    registration_end_time = models.BigIntegerField(
        null=True, 
        blank=True,
        help_text="Registration end time as Unix timestamp"
    )
    
    campaign_start_time = models.BigIntegerField(
        null=True, 
        blank=True,
        help_text="Campaign start time as Unix timestamp"
    )
    
    campaign_end_time = models.BigIntegerField(
        null=True, 
        blank=True,
        help_text="Campaign end time as Unix timestamp"
    )
    
    # Additional fields that might be useful
    campaign_type = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Type of campaign (e.g., MY_CAMPAIGNS)"
    )
    
    # Store the complete raw data from TikTok API for future reference
    raw_data = models.JSONField(
        null=True,
        blank=True,
        help_text="Complete raw campaign data from TikTok API"
    )
    
    # Sync tracking
    last_synced_at = models.DateTimeField(
        auto_now=True,
        help_text="When this campaign data was last synced from TikTok API"
    )
    
    class Meta:
        db_table = 'tiktok_campaigns'
        ordering = ['-campaign_start_time', '-created_at']
        indexes = [
            models.Index(fields=['campaign_id']),
            models.Index(fields=['status']),
            models.Index(fields=['campaign_start_time']),
            models.Index(fields=['campaign_end_time']),
            models.Index(fields=['last_synced_at']),
        ]
    
    def __str__(self):
        return f"Campaign-{self.name} ({self.campaign_id})"
    
    @property
    def registration_start_datetime(self):
        """Convert registration_start_time to datetime object."""
        if self.registration_start_time:
            from datetime import datetime
            return datetime.fromtimestamp(self.registration_start_time)
        return None
    
    @property
    def registration_end_datetime(self):
        """Convert registration_end_time to datetime object."""
        if self.registration_end_time:
            from datetime import datetime
            return datetime.fromtimestamp(self.registration_end_time)
        return None
    
    @property
    def campaign_start_datetime(self):
        """Convert campaign_start_time to datetime object."""
        if self.campaign_start_time:
            from datetime import datetime
            return datetime.fromtimestamp(self.campaign_start_time)
        return None
    
    @property
    def campaign_end_datetime(self):
        """Convert campaign_end_time to datetime object."""
        if self.campaign_end_time:
            from datetime import datetime
            return datetime.fromtimestamp(self.campaign_end_time)
        return None
    
    def is_registration_open(self):
        """Check if campaign registration is currently open."""
        from datetime import datetime
        now = datetime.now().timestamp()
        
        if not self.registration_start_time or not self.registration_end_time:
            return False
            
        return self.registration_start_time <= now <= self.registration_end_time
    
    def is_campaign_active(self):
        """Check if campaign is currently active."""
        from datetime import datetime
        now = datetime.now().timestamp()
        
        if not self.campaign_start_time or not self.campaign_end_time:
            return False
            
        return self.campaign_start_time <= now <= self.campaign_end_time
