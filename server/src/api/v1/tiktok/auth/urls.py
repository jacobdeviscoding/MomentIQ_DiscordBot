from django.urls import path, include
from .creator_auth import  TikTokCallBackView


urlpatterns = [
    path("callback/", TikTokCallBackView.as_view(), name="tiktok_callback")
]
