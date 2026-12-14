import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.tenancy.context import reset_current_tenant
from apps.tenancy.models import Tenant

PASSWORD = "s3cret-pass"


@pytest.fixture(autouse=True)
def _clean_tenant_context():
    reset_current_tenant()
    cache.clear()  # login throttle state
    yield
    reset_current_tenant()


@pytest.fixture
def tenant_a(db):
    return Tenant.objects.create(name="A Traders")


@pytest.fixture
def tenant_b(db):
    return Tenant.objects.create(name="B Traders")


@pytest.fixture
def make_user(db):
    counter = iter(range(1_000_000, 9_999_999))

    def _make(tenant, role, **kw):
        phone = kw.pop("phone", f"0171{next(counter):07d}")
        return User.objects.create_user(phone, PASSWORD, tenant=tenant, role=role, name=role, **kw)

    return _make


@pytest.fixture
def owner_a(tenant_a, make_user):
    return make_user(tenant_a, Role.OWNER)


@pytest.fixture
def sr_a(tenant_a, make_user):
    return make_user(tenant_a, Role.SR)


@pytest.fixture
def owner_b(tenant_b, make_user):
    return make_user(tenant_b, Role.OWNER)


def login(user):
    client = APIClient()
    r = client.post("/api/auth/login/", {"phone": user.phone, "password": PASSWORD}, format="json")
    assert r.status_code == 200, r.content
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
    return client


@pytest.fixture
def api_login():
    return login
