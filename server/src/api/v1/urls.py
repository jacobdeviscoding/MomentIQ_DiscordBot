from django.urls import path, include

urlpatterns = [
    path("tiktok/", include("api.v1.tiktok.urls")),
]