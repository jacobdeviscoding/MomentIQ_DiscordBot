from enum import Enum

TIKTOK_SHOWCASE_PRODUCT = "Add Showcase Products"
TIKTOK_AUTH = "TikTok Auth"
TIKTOK_COLLABORATIONS = "TikTok Collaborations"
TIKTOK_TARGET_COLLABORATION = "TikTok Target Collaborations"
TIKTOK_CAMPAIGNS = "TikTok Campaigns"
TIKTOK_ORDERS = "TikTok Orders"
TIKTOK_SAMPLE_APPLICATIONS = "TikTok Sample Applications"
TIKTOK_METRICS = "TikTok Metrics"
TIKTOK_CREATOR = "TikTok Creator"
CREATORS = "Creators"


class CeleryQueue(Enum):
    URGENT = "urgent"
    DEFAULT = "default"

    def __str__(self):
        return self.value

    def task_name(self, identifier):
        """Convenience method for creating a task name"""
        return f"{self.value}:{identifier}"
