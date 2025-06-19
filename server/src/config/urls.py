from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from django.conf import settings
from django.contrib import admin
from django.urls import path, include
from django.conf.urls.static import static


urlpatterns = [
    path("dashboard/", admin.site.urls),
    path("v1/", include("api.v1.urls")),
]

if settings.SWAGGER_ENABLE:
    urlpatterns.extend(
        [
            path("api/schema.json", SpectacularAPIView.as_view(), name="schema"),
            path(
                "swagger",
                SpectacularSwaggerView.as_view(url_name="schema"),
                name="swagger",
            ),
        ]  # type: ignore
    )

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
