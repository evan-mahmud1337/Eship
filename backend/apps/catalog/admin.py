from django.contrib import admin

from .models import Principal


@admin.register(Principal)
class PrincipalAdmin(admin.ModelAdmin):
    """Platform-staff view across all distributors (read-mostly support tool)."""

    list_display = ("name", "tenant", "is_active", "updated_at")
    list_filter = ("is_active", "tenant")
    search_fields = ("name",)
    readonly_fields = ("tenant",)

    def get_queryset(self, request):
        return Principal.all_tenants.select_related("tenant")

    def has_add_permission(self, request):
        return False  # companies are created by the distributor, inside its tenant
