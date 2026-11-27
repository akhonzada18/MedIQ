from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

admin.site.site_header = "Med IQ Admin"
admin.site.site_title = "Med IQ Content Portal"
admin.site.index_title = "Medical Content & Exam Management"


def health_check(_request):
    return JsonResponse({"status": "ok", "service": "mediq-backend"})


urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.taxonomy.urls")),
    path("api/v1/", include("apps.content.urls")),
    path("api/v1/", include("apps.practice.urls")),
    path("api/v1/admin/", include("apps.content.admin_api")),
    path("api/v1/admin/", include("apps.accounts.admin_api")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
