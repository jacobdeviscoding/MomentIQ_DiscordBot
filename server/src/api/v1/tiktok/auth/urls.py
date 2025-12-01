from django.urls import path, include
from .creator_auth import TikTokCallBackView, TikTokVerifyAuthView, TikTokUnauthorizeView
from .partner_auth import TikTokPartnerCallBackView
from .partner_verify import TikTokPartnerVerifyAuthView, TikTokPartnerInfoView


urlpatterns = [
    path("callback/", TikTokCallBackView.as_view(), name="tiktok_callback"),
    path("partner-callback/", TikTokPartnerCallBackView.as_view(), name="tiktok_partner_callback"),
    path(
        "discord-user-auth-verification/",
        TikTokVerifyAuthView.as_view(),
        name="auth-verify",
    ),
    path(
        "unauthorize/",
        TikTokUnauthorizeView.as_view(),
        name="unauthorize",
    ),
    path(
        "partner-auth-verification/",
        TikTokPartnerVerifyAuthView.as_view(),
        name="partner-auth-verify",
    ),
    path(
        "partner-info/",
        TikTokPartnerInfoView.as_view(),
        name="partner-info",
    ),
]
