from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from django.contrib import admin
from django.urls import path, include


urlpatterns = [
    path("dashboard/", admin.site.urls),
    path("v1/", include("api.v1.urls")),
    path(
        "swagger",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger",
    ),
]
