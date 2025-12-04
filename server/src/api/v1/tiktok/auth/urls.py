from django.urls import path, include
from .creator_auth import (
    TikTokCallBackView,
    TikTokVerifyAuthView,
    TikTokUnauthorizeView,
    TikTokAuthStartView,
    TikTokLinkCodeView,
    DiscordOAuthStartView,
    DiscordOAuthCallbackView,
)
from .partner_auth import TikTokPartnerCallBackView
from .partner_verify import TikTokPartnerVerifyAuthView, TikTokPartnerInfoView


urlpatterns = [
    # New: Universal auth start endpoint (generates code and redirects to TikTok)
    path("start/", TikTokAuthStartView.as_view(), name="tiktok_auth_start"),

    # New: Link Discord to TikTok using code
    path("link/", TikTokLinkCodeView.as_view(), name="tiktok_link_code"),

    # Discord OAuth2 for auto-linking (works for existing Discord members)
    path("discord-oauth/", DiscordOAuthStartView.as_view(), name="discord_oauth_start"),
    path("discord-callback/", DiscordOAuthCallbackView.as_view(), name="discord_oauth_callback"),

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
