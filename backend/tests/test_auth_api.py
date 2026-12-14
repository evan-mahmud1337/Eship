import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.tenancy.context import get_current_tenant_id

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db


def test_login_with_local_format_returns_tenant_and_role(sr_a):
    local = "0" + sr_a.phone[4:]  # +8801… → 01…
    r = APIClient().post("/api/auth/login/", {"phone": local, "password": PASSWORD}, format="json")
    assert r.status_code == 200
    assert r.data["user"]["role"] == "SR"
    assert r.data["user"]["tenant"]["id"] == sr_a.tenant_id
    assert {"access", "refresh"} <= r.data.keys()


@pytest.mark.parametrize("phone,password", [("01799999999", PASSWORD), (None, "wrong"), ("garbage", PASSWORD)])
def test_login_rejects_bad_credentials(sr_a, phone, password):
    r = APIClient().post("/api/auth/login/", {"phone": phone or sr_a.phone, "password": password}, format="json")
    assert r.status_code == 400


def test_login_rejected_for_inactive_tenant(sr_a):
    sr_a.tenant.is_active = False
    sr_a.tenant.save()
    r = APIClient().post("/api/auth/login/", {"phone": sr_a.phone, "password": PASSWORD}, format="json")
    assert r.status_code == 400


def test_token_rejected_after_tenant_disabled(sr_a, api_login):
    client = api_login(sr_a)
    sr_a.tenant.is_active = False
    sr_a.tenant.save()
    assert client.get("/api/me/").status_code == 401


def test_token_rejected_after_user_moved_tenant(sr_a, tenant_b, api_login):
    client = api_login(sr_a)
    User.objects.filter(pk=sr_a.pk).update(tenant=tenant_b)
    assert client.get("/api/me/").status_code == 401


def test_superuser_cannot_use_app_api(db):
    User.objects.create_superuser("01900000000", PASSWORD, name="staff")
    r = APIClient().post("/api/auth/login/", {"phone": "01900000000", "password": PASSWORD}, format="json")
    assert r.status_code == 400


def test_me_requires_auth(db):
    assert APIClient().get("/api/me/").status_code == 401


def test_refresh_keeps_tenant_claim(sr_a):
    c = APIClient()
    r = c.post("/api/auth/login/", {"phone": sr_a.phone, "password": PASSWORD}, format="json")
    r2 = c.post("/api/auth/refresh/", {"refresh": r.data["refresh"]}, format="json")
    assert r2.status_code == 200
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r2.data['access']}")
    assert c.get("/api/me/").data["tenant"]["id"] == sr_a.tenant_id


def test_tenant_context_does_not_leak_past_request(sr_a, api_login):
    api_login(sr_a).get("/api/me/")
    assert get_current_tenant_id() is None


def test_sr_token_rejected_on_admin_endpoint(sr_a, api_login):
    client = api_login(sr_a)
    assert client.get("/api/users/").status_code == 403
    r = client.post("/api/users/", {"phone": "01811111111", "name": "x", "role": "SR", "password": "Tk-9xq2mz"},
                    format="json")
    assert r.status_code == 403


@pytest.mark.parametrize("role", [Role.SR, Role.DELIVERY, Role.ACCOUNTANT])
def test_non_management_roles_rejected_on_users(role, tenant_a, make_user, api_login):
    assert api_login(make_user(tenant_a, role)).get("/api/users/").status_code == 403


def test_owner_lists_only_own_tenant_users(owner_a, sr_a, owner_b, api_login):
    r = api_login(owner_a).get("/api/users/")
    assert r.status_code == 200
    assert {u["id"] for u in r.data["results"]} == {owner_a.pk, sr_a.pk}


def test_owner_cannot_fetch_or_edit_other_tenant_user(owner_a, owner_b, api_login):
    client = api_login(owner_a)
    assert client.get(f"/api/users/{owner_b.pk}/").status_code == 404
    assert client.patch(f"/api/users/{owner_b.pk}/", {"name": "pwned"}, format="json").status_code == 404
    owner_b.refresh_from_db()
    assert owner_b.name != "pwned"


def test_owner_creates_sr_in_own_tenant(owner_a, api_login):
    r = api_login(owner_a).post(
        "/api/users/", {"phone": "০১৮১১১১১১১১", "name": "করিম", "role": "SR", "password": "Tk-9xq2mz"}, format="json")
    assert r.status_code == 201, r.data
    u = User.objects.get(pk=r.data["id"])
    assert (u.tenant_id, u.role, u.phone) == (owner_a.tenant_id, "SR", "+8801811111111")
    assert "password" not in r.data
    # The new SR can log in.
    login = APIClient().post("/api/auth/login/", {"phone": "01811111111", "password": "Tk-9xq2mz"}, format="json")
    assert login.status_code == 200


def test_tenant_cannot_be_chosen_by_client(owner_a, tenant_b, api_login):
    r = api_login(owner_a).post("/api/users/", {"phone": "01811111112", "name": "x", "role": "SR",
                                                "password": "Tk-9xq2mz", "tenant": tenant_b.pk}, format="json")
    assert r.status_code == 201
    assert User.objects.get(pk=r.data["id"]).tenant_id == owner_a.tenant_id


def test_duplicate_phone_rejected_across_tenants(owner_a, owner_b, api_login):
    r = api_login(owner_a).post("/api/users/", {"phone": owner_b.phone, "name": "x", "role": "SR",
                                                "password": "Tk-9xq2mz"}, format="json")
    assert r.status_code == 400


def test_admin_cannot_create_owner(tenant_a, make_user, api_login):
    admin = make_user(tenant_a, Role.ADMIN)
    r = api_login(admin).post("/api/users/", {"phone": "01811111113", "name": "x", "role": "OWNER",
                                              "password": "Tk-9xq2mz"}, format="json")
    assert r.status_code == 400


def test_bengali_is_default_language(db):
    r = APIClient().post("/api/auth/login/", {"phone": "bad", "password": "x"}, format="json")
    assert r.status_code == 400
    assert r["Content-Language"] == "bn"


def test_health(db):
    assert APIClient().get("/api/health/").data == {"status": "ok"}


def test_errors_are_in_bengali_by_default(sr_a):
    r = APIClient().post("/api/auth/login/", {"phone": sr_a.phone, "password": "wrong"}, format="json")
    assert "মোবাইল নম্বর বা পাসওয়ার্ড ভুল।" in str(r.data)


def test_english_available_on_request(sr_a):
    r = APIClient().post("/api/auth/login/", {"phone": sr_a.phone, "password": "wrong"}, format="json",
                         HTTP_ACCEPT_LANGUAGE="en")
    assert "Incorrect mobile number or password." in str(r.data)


def test_role_label_localised(sr_a, api_login):
    assert api_login(sr_a).get("/api/me/").data["role_label"] == "এসআর"


def test_admin_site_user_add_page_renders(db, client):
    User.objects.create_superuser("01900000001", PASSWORD, name="staff")
    client.login(phone="01900000001", password=PASSWORD)
    assert client.get("/admin/accounts/user/add/").status_code == 200
    assert client.get("/admin/accounts/user/").status_code == 200
