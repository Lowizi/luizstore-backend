"""
URL configuration for LuizStores backend.
"""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView  # type: ignore
from drf_spectacular.views import SpectacularRedocView, SpectacularSwaggerView


def health_check(request):
    """Health check endpoint for deployment platforms."""
    return JsonResponse({"status": "ok", "message": "LuizStores API is running"})


urlpatterns = [
    path("", health_check, name="health_check"),
    path("admin/", admin.site.urls),
    path("api/auth/", include("authentication.urls")),
    # path('api/products/', include('products.urls')),  # Phase 2
    # path('api/orders/', include('orders.urls')),      # Phase 3
    # API Documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
