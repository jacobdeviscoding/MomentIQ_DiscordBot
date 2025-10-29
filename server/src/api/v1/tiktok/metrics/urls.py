"""
URL patterns for TikTok Daily Metrics API endpoints.
"""

from django.urls import path
from .daily_metrics import (
    GetLatestMetricsView,
    GetHistoricalMetricsView,
    CollectMetricsView
)

urlpatterns = [
    # GET /api/v1/tiktok/metrics/latest/
    path("latest/", GetLatestMetricsView.as_view(), name="get_latest_metrics"),

    # GET /api/v1/tiktok/metrics/historical/
    path("historical/", GetHistoricalMetricsView.as_view(), name="get_historical_metrics"),

    # POST /api/v1/tiktok/metrics/collect/
    path("collect/", CollectMetricsView.as_view(), name="collect_metrics"),
]
