
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("sharing/", include("sharing.urls")),
    path("audit/", include("audit.urls")),
    path("", RedirectView.as_view(
        pattern_name="dashboard",
        permanent=False
    )),
    path("", include("accounts.urls")),
    path("documents/", include("documents.urls")),
]
