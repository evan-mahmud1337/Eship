from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),  # Django admin: platform staff only
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.common.urls")),
    path("api/", include("apps.catalog.urls")),
    path("i18n/", include("django.conf.urls.i18n")),  # language switcher (set_language)
    path("", include("apps.webadmin.urls")),  # distributor web admin
]
