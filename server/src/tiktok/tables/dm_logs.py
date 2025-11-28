from django.db import models
from core.mixins import CreatedAndUpdatedAtMixin


class DMLog(CreatedAndUpdatedAtMixin):
    """
    Model to persistently track Discord DM history.
    
    This model records every DM attempt, success, failure, and queued message
    for debugging and monitoring purposes.
    """
    
    # Status choices
    STATUS_CHOICES = [
        ('SENT', 'Sent Successfully'),
        ('FAILED', 'Failed'),
        ('QUEUED', 'Queued'),
        ('PROCESSED', 'Processed from Queue'),
        ('RATE_LIMITED', 'Rate Limited'),
    ]
    
    # DM Type choices
    DM_TYPE_CHOICES = [
        ('SHOWCASE_UPDATE', 'Showcase Update'),
        ('SAMPLE_APPLICATION', 'Sample Application'),
        ('MANUAL', 'Manual/Test'),
        ('OTHER', 'Other'),
    ]
    
    # Recipient information
    discord_id = models.CharField(max_length=100, db_index=True, help_text="Discord ID of the recipient")
    creator = models.CharField(max_length=200, null=True, blank=True, db_index=True, help_text="Creator username (if available)")
    
    # DM details
    dm_type = models.CharField(max_length=50, choices=DM_TYPE_CHOICES, default='OTHER', db_index=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='SENT', db_index=True)
    
    # Embed content
    embed_title = models.CharField(max_length=500, null=True, blank=True, help_text="Title of the embed")
    embed_description = models.TextField(null=True, blank=True, help_text="Description of the embed")
    embed_content = models.JSONField(default=dict, blank=True, help_text="Full embed JSON content")
    
    # Related records
    showcase_update = models.ForeignKey(
        'ShowcaseUpdate',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='dm_logs',
        help_text="Related showcase update (if applicable)"
    )
    
    # Error tracking
    error_message = models.TextField(null=True, blank=True, help_text="Error message if DM failed")
    
    # Processing information
    queued_at = models.DateTimeField(null=True, blank=True, help_text="When the DM was queued")
    processed_at = models.DateTimeField(null=True, blank=True, help_text="When the DM was processed from queue")
    retry_count = models.IntegerField(default=0, help_text="Number of retry attempts")
    
    # Metadata
    triggered_by = models.CharField(max_length=100, null=True, blank=True, help_text="What triggered this DM (e.g., 'cron_job', 'manual', 'api')")
    batch_id = models.CharField(max_length=100, null=True, blank=True, db_index=True, help_text="Batch ID for grouping related DMs")
    
    class Meta:
        db_table = 'tiktok_dm_logs'
        indexes = [
            models.Index(fields=['discord_id', 'status']),
            models.Index(fields=['dm_type', 'status']),
            models.Index(fields=['created_at', 'status']),
            models.Index(fields=['batch_id', 'status']),
        ]
        ordering = ['-created_at']
        
    def __str__(self):
        return f"DM to {self.discord_id} ({self.dm_type}) - {self.status}"
    
    @property
    def is_successful(self):
        """Check if the DM was sent successfully"""
        return self.status in ['SENT', 'PROCESSED']
    
    @property
    def is_pending(self):
        """Check if the DM is still pending"""
        return self.status in ['QUEUED', 'RATE_LIMITED']
    
    def mark_as_sent(self):
        """Mark the DM as successfully sent"""
        from django.utils import timezone
        self.status = 'SENT'
        self.processed_at = timezone.now()
        self.save(update_fields=['status', 'processed_at', 'updated_at'])
    
    def mark_as_failed(self, error_message: str):
        """Mark the DM as failed"""
        self.status = 'FAILED'
        self.error_message = error_message
        self.save(update_fields=['status', 'error_message', 'updated_at'])
    
    def mark_as_queued(self):
        """Mark the DM as queued"""
        from django.utils import timezone
        self.status = 'QUEUED'
        self.queued_at = timezone.now()
        self.save(update_fields=['status', 'queued_at', 'updated_at'])
    
    def increment_retry(self):
        """Increment the retry count"""
        self.retry_count += 1
        self.save(update_fields=['retry_count', 'updated_at'])
    
    @classmethod
    def log_dm_attempt(cls, discord_id, embed, status, dm_type='OTHER', 
                       creator=None, showcase_update=None, error_message=None,
                       triggered_by=None, batch_id=None):
        """
        Create a new DM log entry.
        
        Args:
            discord_id: Discord ID of the recipient
            embed: The embed dict that was sent
            status: Status of the DM attempt
            dm_type: Type of DM
            creator: Creator username (optional)
            showcase_update: Related ShowcaseUpdate instance (optional)
            error_message: Error message if failed (optional)
            triggered_by: What triggered the DM (optional)
            batch_id: Batch ID for grouping (optional)
        
        Returns:
            DMLog instance
        """
        from django.utils import timezone
        
        log = cls(
            discord_id=discord_id,
            creator=creator,
            dm_type=dm_type,
            status=status,
            embed_title=embed.get('title', '') if isinstance(embed, dict) else '',
            embed_description=embed.get('description', '')[:1000] if isinstance(embed, dict) else '',
            embed_content=embed if isinstance(embed, dict) else {},
            showcase_update=showcase_update,
            error_message=error_message,
            triggered_by=triggered_by,
            batch_id=batch_id,
        )
        
        if status == 'QUEUED':
            log.queued_at = timezone.now()
        
        log.save()
        return log

