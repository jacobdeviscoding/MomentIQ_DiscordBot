from django.urls import path, include
from .creator_auth import TikTokCallBackView, TikTokVerifyAuthView


urlpatterns = [
    path("callback/", TikTokCallBackView.as_view(), name="tiktok_callback"),
    path(
        "discord-user-auth-verification/",
        TikTokVerifyAuthView.as_view(),
        name="auth-verify",
    ),
]
