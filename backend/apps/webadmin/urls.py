from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "web"

# Every view here except login/logout must be wrapped in @management_view (enforced by a test).
urlpatterns = [
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.home, name="home"),
    path("staff/", views.staff_list, name="staff"),
    path("staff/new/", views.staff_create, name="staff-new"),
    path("staff/<int:pk>/edit/", views.staff_edit, name="staff-edit"),
    path("staff/<int:pk>/active/", views.staff_set_active, name="staff-active"),
    path("companies/", views.company_list, name="companies"),
    path("companies/new/", views.company_create, name="company-new"),
    path("companies/<int:pk>/edit/", views.company_edit, name="company-edit"),
    path("companies/<int:pk>/active/", views.company_set_active, name="company-active"),
]
