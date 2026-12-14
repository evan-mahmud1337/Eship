"""The current tenant for this request / task.

Set by authentication (TenantJWTAuthentication) for API requests, and by
`tenant_context()` for scripts, seeds and tests. Stored in a ContextVar so it is
safe under threads and async.
"""
from contextlib import contextmanager
from contextvars import ContextVar

_current_tenant_id: ContextVar[int | None] = ContextVar("current_tenant_id", default=None)


class NoTenantContext(RuntimeError):
    """Raised when tenant-scoped data is touched with no tenant in context (fail closed)."""


def get_current_tenant_id() -> int | None:
    return _current_tenant_id.get()


def set_current_tenant_id(tenant_id: int | None):
    return _current_tenant_id.set(tenant_id)


def reset_current_tenant(token=None):
    if token is not None:
        _current_tenant_id.reset(token)
    else:
        _current_tenant_id.set(None)


@contextmanager
def tenant_context(tenant):
    """Run a block as `tenant` (a Tenant instance or id)."""
    tenant_id = getattr(tenant, "pk", tenant)
    token = _current_tenant_id.set(tenant_id)
    try:
        yield
    finally:
        _current_tenant_id.reset(token)
