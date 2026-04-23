from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", include("public.urls", namespace="public")),
    path("booking/", include("booking.urls")),
    path("accounts/", include("accounts.urls")),
    path("ai/", include("ai_assistant.urls")),
]

if getattr(settings, "ENABLE_ALLAUTH", False):
    urlpatterns.append(path("social/", include("allauth.urls")))

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
