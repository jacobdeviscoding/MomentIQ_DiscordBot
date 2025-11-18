from django.urls import path, include

urlpatterns = [
    path("tiktok/", include("api.v1.tiktok.urls")),
    path("creators/", include("api.v1.creators.urls")),
]