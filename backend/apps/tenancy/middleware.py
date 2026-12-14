from .context import reset_current_tenant


class TenantContextResetMiddleware:
    """Clears the tenant context after every request so it cannot leak to the next
    request served by the same worker thread."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        reset_current_tenant()
        try:
            return self.get_response(request)
        finally:
            reset_current_tenant()
