"""
URL patterns for TikTok Daily Metrics API endpoints.
"""

from django.urls import path
from tiktok.views.daily_metrics import (
    get_latest_metrics,
    get_historical_metrics,
    collect_metrics
)

urlpatterns = [
    # GET /api/v1/tiktok/metrics/latest/
    path("latest/", get_latest_metrics, name="get_latest_metrics"),
    
    # GET /api/v1/tiktok/metrics/historical/
    path("historical/", get_historical_metrics, name="get_historical_metrics"),
    
    # POST /api/v1/tiktok/metrics/collect/
    path("collect/", collect_metrics, name="collect_metrics"),
]
