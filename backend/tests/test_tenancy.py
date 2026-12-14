import pytest

from apps.accounts.models import User
from apps.tenancy.context import NoTenantContext, tenant_context
from tests.testapp.models import Widget

pytestmark = pytest.mark.django_db


def test_manager_fails_closed_without_tenant(tenant_a):
    with pytest.raises(NoTenantContext):
        list(Widget.objects.all())


def test_save_without_tenant_is_refused():
    with pytest.raises(NoTenantContext):
        Widget(name="x").save()


def test_rows_are_scoped_to_current_tenant(tenant_a, tenant_b):
    with tenant_context(tenant_a):
        Widget.objects.create(name="a1")
        Widget.objects.create(name="a2")
    with tenant_context(tenant_b):
        Widget.objects.create(name="b1")
        assert list(Widget.objects.values_list("name", flat=True)) == ["b1"]
        assert not Widget.objects.filter(name="a1").exists()
    with tenant_context(tenant_a):
        assert sorted(Widget.objects.values_list("name", flat=True)) == ["a1", "a2"]
    assert Widget.all_tenants.count() == 3


def test_tenant_is_stamped_from_context(tenant_a):
    with tenant_context(tenant_a):
        w = Widget.objects.create(name="x")
    assert w.tenant_id == tenant_a.pk


def test_cannot_write_other_tenants_row(tenant_a, tenant_b):
    with tenant_context(tenant_a):
        w = Widget.objects.create(name="x")
    with tenant_context(tenant_b), pytest.raises(PermissionError):
        w.name = "hijack"
        w.save()


def test_context_restored_after_block(tenant_a, tenant_b):
    with tenant_context(tenant_a):
        with tenant_context(tenant_b):
            pass
        Widget.objects.create(name="still-a")
    assert Widget.all_tenants.get().tenant_id == tenant_a.pk


def test_user_tenant_objects_scoped(owner_a, owner_b, tenant_a):
    with tenant_context(tenant_a):
        assert list(User.tenant_objects.all()) == [owner_a]
