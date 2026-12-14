import pytest
from django.test import Client
from django.urls import URLPattern, get_resolver

from apps.accounts.models import Role, User
from apps.tenancy.context import get_current_tenant_id

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db

NEW_PW = "Tk-9xq2mz"


def web(user):
    c = Client()
    r = c.post("/login/", {"username": user.phone, "password": PASSWORD})
    assert r.status_code == 302, r.content.decode()[:500]
    return c


# --- protection -------------------------------------------------------------

def test_every_webadmin_view_is_protected():
    import apps.webadmin.urls as urls
    public = {"login", "logout"}
    for p in urls.urlpatterns:
        assert isinstance(p, URLPattern)
        if p.name not in public:
            assert getattr(p.callback, "management_protected", False), f"{p.name} lacks @management_view"


@pytest.mark.parametrize("url", ["/", "/staff/", "/staff/new/"])
def test_anonymous_redirected_to_login(url):
    r = Client().get(url)
    assert r.status_code == 302 and r["Location"].startswith("/login/")


BN_DIGITS = "০১২৩৪৫৬৭৮৯"


@pytest.mark.parametrize("role", [Role.SR, Role.DELIVERY, Role.ACCOUNTANT])
def test_field_roles_cannot_log_in_to_office(role, tenant_a, make_user):
    u = make_user(tenant_a, role)
    c = Client()
    r = c.post("/login/", {"username": u.phone, "password": PASSWORD})
    assert r.status_code == 200
    assert "_auth_user_id" not in c.session
    assert "not_management" in [e.code for e in r.context["form"].non_field_errors().as_data()]


def test_superuser_cannot_log_in_to_office(db):
    User.objects.create_superuser("01900000000", PASSWORD, name="staff")
    assert Client().post("/login/", {"username": "01900000000", "password": PASSWORD}).status_code == 200


def test_login_accepts_local_and_bengali_digits(owner_a):
    local = "0" + owner_a.phone[4:]  # +8801… → 01…
    assert Client().post("/login/", {"username": local, "password": PASSWORD}).status_code == 302
    bn = "".join(BN_DIGITS[int(d)] for d in local)
    assert Client().post("/login/", {"username": bn, "password": PASSWORD}).status_code == 302


def test_session_ends_when_demoted(owner_a, tenant_a, make_user):
    admin = make_user(tenant_a, Role.ADMIN)
    c = web(admin)
    User.objects.filter(pk=admin.pk).update(role=Role.SR)
    r = c.get("/staff/")
    assert r.status_code == 302 and r["Location"] == "/login/"
    assert c.get("/staff/").status_code == 302  # logged out for good


def test_session_ends_when_tenant_disabled(owner_a):
    c = web(owner_a)
    owner_a.tenant.is_active = False
    owner_a.tenant.save()
    assert c.get("/").status_code == 302


def test_tenant_context_cleared_after_page(owner_a):
    web(owner_a).get("/staff/")
    assert get_current_tenant_id() is None


# --- staff list / isolation ---------------------------------------------------

def test_staff_list_shows_only_own_tenant(owner_a, sr_a, owner_b):
    html = web(owner_a).get("/staff/").content.decode()
    assert sr_a.phone_local in html and owner_a.phone_local in html
    assert owner_b.phone_local not in html


def test_cannot_open_other_tenants_user(owner_a, owner_b):
    c = web(owner_a)
    assert c.get(f"/staff/{owner_b.pk}/edit/").status_code == 404
    assert c.post(f"/staff/{owner_b.pk}/active/", {"active": "0"}).status_code == 404
    owner_b.refresh_from_db()
    assert owner_b.is_active


# --- add / edit / deactivate --------------------------------------------------

def test_owner_adds_sr_who_can_then_use_the_api(owner_a):
    c = web(owner_a)
    r = c.post("/staff/new/", {"name": "করিম", "phone": "01811111111", "role": "SR", "password": NEW_PW})
    assert r.status_code == 302 and r["Location"] == "/staff/"
    sr = User.objects.get(phone="+8801811111111")
    assert (sr.tenant_id, sr.role, sr.name) == (owner_a.tenant_id, "SR", "করিম")
    from rest_framework.test import APIClient
    login = APIClient().post("/api/auth/login/", {"phone": "01811111111", "password": NEW_PW}, format="json")
    assert login.status_code == 200 and login.data["user"]["role"] == "SR"


@pytest.mark.parametrize("data,field", [
    ({"name": "x", "phone": "123", "role": "SR", "password": NEW_PW}, "phone"),
    ({"name": "x", "phone": "01811111111", "role": "SR", "password": ""}, "password"),
    ({"name": "x", "phone": "01811111111", "role": "SR", "password": "123456"}, "password"),
    ({"name": "", "phone": "01811111111", "role": "SR", "password": NEW_PW}, "name"),
])
def test_add_staff_validation(owner_a, data, field):
    r = web(owner_a).post("/staff/new/", data)
    assert r.status_code == 200
    assert field in r.context["form"].errors
    assert not User.objects.filter(phone="+8801811111111").exists()


def test_duplicate_phone_rejected_even_from_other_tenant(owner_a, owner_b):
    r = web(owner_a).post("/staff/new/", {"name": "x", "phone": owner_b.phone, "role": "SR", "password": NEW_PW})
    assert "phone" in r.context["form"].errors


def test_admin_cannot_create_or_edit_owner(owner_a, tenant_a, make_user):
    admin = make_user(tenant_a, Role.ADMIN)
    c = web(admin)
    r = c.post("/staff/new/", {"name": "x", "phone": "01811111112", "role": "OWNER", "password": NEW_PW})
    assert "role" in r.context["form"].errors
    assert c.get(f"/staff/{owner_a.pk}/edit/").status_code == 302  # bounced with a message
    c.post(f"/staff/{owner_a.pk}/active/", {"active": "0"})
    owner_a.refresh_from_db()
    assert owner_a.is_active


def test_edit_keeps_password_when_blank(owner_a, sr_a):
    c = web(owner_a)
    r = c.post(f"/staff/{sr_a.pk}/edit/", {"name": "নতুন নাম", "phone": sr_a.phone, "role": "DELIVERY", "password": ""})
    assert r.status_code == 302
    sr_a.refresh_from_db()
    assert (sr_a.name, sr_a.role) == ("নতুন নাম", "DELIVERY")
    assert sr_a.check_password(PASSWORD)


def test_cannot_change_own_role(owner_a):
    c = web(owner_a)
    c.post(f"/staff/{owner_a.pk}/edit/", {"name": "me", "phone": owner_a.phone, "role": "SR", "password": ""})
    owner_a.refresh_from_db()
    assert owner_a.role == "OWNER"


def test_deactivate_with_htmx_returns_row_and_blocks_login(owner_a, sr_a):
    c = web(owner_a)
    r = c.post(f"/staff/{sr_a.pk}/active/", {"active": "0"}, HTTP_HX_REQUEST="true")
    assert r.status_code == 200
    assert f'id="staff-{sr_a.pk}"' in r.content.decode() and "<html" not in r.content.decode()
    sr_a.refresh_from_db()
    assert not sr_a.is_active
    from rest_framework.test import APIClient
    assert APIClient().post("/api/auth/login/", {"phone": sr_a.phone, "password": PASSWORD},
                            format="json").status_code == 400
    c.post(f"/staff/{sr_a.pk}/active/", {"active": "1"})
    sr_a.refresh_from_db()
    assert sr_a.is_active


def test_cannot_deactivate_self(owner_a):
    web(owner_a).post(f"/staff/{owner_a.pk}/active/", {"active": "0"})
    owner_a.refresh_from_db()
    assert owner_a.is_active


def test_set_active_requires_post(owner_a, sr_a):
    assert web(owner_a).get(f"/staff/{sr_a.pk}/active/").status_code == 405


def test_api_admin_cannot_patch_owner(owner_a, tenant_a, make_user, api_login):
    admin = make_user(tenant_a, Role.ADMIN)
    r = api_login(admin).patch(f"/api/users/{owner_a.pk}/", {"is_active": False}, format="json")
    assert r.status_code == 400
    owner_a.refresh_from_db()
    assert owner_a.is_active


# --- language -------------------------------------------------------------------

def test_web_is_bengali_even_if_browser_asks_english(owner_a):
    r = web(owner_a).get("/staff/", HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9")
    assert r["Content-Language"] == "bn"
    assert "স্টাফ" in r.content.decode()


def test_language_switch_to_english(owner_a):
    c = web(owner_a)
    c.post("/i18n/setlang/", {"language": "en", "next": "/staff/"})
    r = c.get("/staff/")
    assert r["Content-Language"] == "en" and "Add staff" in r.content.decode()


def test_login_page_renders_in_bengali():
    r = Client().get("/login/")
    assert r.status_code == 200 and "লগইন" in r.content.decode()


def test_new_staff_form_defaults_to_sr_and_messages_in_bengali(owner_a):
    c = web(owner_a)
    assert c.get("/staff/new/").context["form"].fields["role"].choices[0][0] == "SR"
    r = c.post("/staff/new/", {"name": "x", "phone": "01811111111", "role": "SR", "password": "123"})
    assert "পাসওয়ার্ড কমপক্ষে 6 অক্ষরের হতে হবে।" in r.content.decode()
