from django.urls import path, include


urlpatterns = [
    path("auth/", include("api.v1.tiktok.auth.urls")),
    path("creator/", include("api.v1.tiktok.creator.urls")),
    path("seller/", include("api.v1.tiktok.seller.urls")),
    path("partner/", include("api.v1.tiktok.partner.urls")),
    path("metrics/", include("api.v1.tiktok.metrics.urls")),
]