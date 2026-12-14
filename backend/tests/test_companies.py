"""S2: companies (principals) — API and web admin."""
import pytest
from django.db import IntegrityError, transaction
from django.test import Client

from apps.accounts.models import Role
from apps.catalog.models import Principal
from apps.tenancy.context import tenant_context

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db


def web(user):
    c = Client()
    assert c.post("/login/", {"username": user.phone, "password": PASSWORD}).status_code == 302
    return c


def company(tenant, name, **kw):
    with tenant_context(tenant):
        return Principal.objects.create(name=name, **kw)


# --- model / tenancy -------------------------------------------------------------

def test_name_unique_per_tenant_case_insensitive_in_db(tenant_a):
    company(tenant_a, "Alo Foods")
    with pytest.raises(IntegrityError), transaction.atomic():
        company(tenant_a, "ALO FOODS")


def test_same_name_allowed_in_another_tenant(tenant_a, tenant_b):
    company(tenant_a, "Alo Foods")
    company(tenant_b, "Alo Foods")
    assert Principal.all_tenants.count() == 2


def test_bengali_names_round_trip(tenant_a):
    c = company(tenant_a, "আলো ফুডস")
    with tenant_context(tenant_a):
        assert Principal.objects.get(pk=c.pk).name == "আলো ফুডস"


# --- API -------------------------------------------------------------------------

def test_owner_creates_and_lists_companies(owner_a, api_login):
    client = api_login(owner_a)
    r = client.post("/api/principals/", {"name": "  আলো   ফুডস "}, format="json")
    assert r.status_code == 201, r.data
    assert r.data["name"] == "আলো ফুডস" and r.data["is_active"] is True
    client.post("/api/principals/", {"name": "নদী কনজিউমার"}, format="json")
    names = [p["name"] for p in client.get("/api/principals/").data["results"]]
    assert sorted(names) == sorted(["আলো ফুডস", "নদী কনজিউমার"])


def test_api_rejects_duplicate_and_blank(owner_a, tenant_a, api_login):
    company(tenant_a, "Alo Foods")
    client = api_login(owner_a)
    assert client.post("/api/principals/", {"name": "alo foods"}, format="json").status_code == 400
    assert client.post("/api/principals/", {"name": "   "}, format="json").status_code == 400


def test_api_rename_and_deactivate(owner_a, tenant_a, api_login):
    c = company(tenant_a, "Alo")
    client = api_login(owner_a)
    r = client.patch(f"/api/principals/{c.pk}/", {"name": "Alo Foods", "is_active": False}, format="json")
    assert r.status_code == 200
    c.refresh_from_db()
    assert (c.name, c.is_active) == ("Alo Foods", False)


def test_api_rename_to_own_name_is_fine(owner_a, tenant_a, api_login):
    c = company(tenant_a, "Alo")
    r = api_login(owner_a).patch(f"/api/principals/{c.pk}/", {"name": "alo"}, format="json")
    assert r.status_code == 200 and r.data["name"] == "alo"


def test_api_has_no_delete(owner_a, tenant_a, api_login):
    c = company(tenant_a, "Alo")
    assert api_login(owner_a).delete(f"/api/principals/{c.pk}/").status_code == 405
    assert Principal.all_tenants.filter(pk=c.pk).exists()


def test_api_tenant_isolation(owner_a, tenant_b, api_login):
    other = company(tenant_b, "Theirs")
    client = api_login(owner_a)
    assert client.get("/api/principals/").data["results"] == []
    assert client.get(f"/api/principals/{other.pk}/").status_code == 404
    assert client.patch(f"/api/principals/{other.pk}/", {"name": "x"}, format="json").status_code == 404


def test_api_tenant_cannot_be_chosen_by_client(owner_a, tenant_b, api_login):
    r = api_login(owner_a).post("/api/principals/", {"name": "Alo", "tenant": tenant_b.pk}, format="json")
    assert Principal.all_tenants.get(pk=r.data["id"]).tenant_id == owner_a.tenant_id


@pytest.mark.parametrize("role", [Role.SR, Role.DELIVERY, Role.ACCOUNTANT])
def test_api_non_management_rejected(role, tenant_a, make_user, api_login):
    client = api_login(make_user(tenant_a, role))
    assert client.get("/api/principals/").status_code == 403
    assert client.post("/api/principals/", {"name": "x"}, format="json").status_code == 403


def test_api_admin_allowed(tenant_a, make_user, api_login):
    r = api_login(make_user(tenant_a, Role.ADMIN)).post("/api/principals/", {"name": "x"}, format="json")
    assert r.status_code == 201


# --- web admin ---------------------------------------------------------------------

def test_web_add_two_companies_done_when(owner_a):
    """S2 'done when': the owner adds 2 companies."""
    c = web(owner_a)
    for name in ["আলো ফুডস", "নদী কনজিউমার"]:
        r = c.post("/companies/new/", {"name": name})
        assert r.status_code == 302 and r["Location"] == "/companies/"
    html = c.get("/companies/").content.decode()
    assert "আলো ফুডস" in html and "নদী কনজিউমার" in html
    assert c.get("/").context["company_count"] == 2


def test_web_duplicate_name_shows_bengali_error(owner_a, tenant_a):
    company(tenant_a, "আলো ফুডস")
    r = web(owner_a).post("/companies/new/", {"name": "আলো  ফুডস"})
    assert r.status_code == 200
    assert "এই নামে একটি কোম্পানি আগে থেকেই আছে।" in r.content.decode()


def test_web_edit_and_toggle(owner_a, tenant_a):
    co = company(tenant_a, "Alo")
    c = web(owner_a)
    assert c.post(f"/companies/{co.pk}/edit/", {"name": "Alo Foods"}).status_code == 302
    r = c.post(f"/companies/{co.pk}/active/", {"active": "0"}, HTTP_HX_REQUEST="true")
    assert f'id="company-{co.pk}"' in r.content.decode() and "<html" not in r.content.decode()
    co.refresh_from_db()
    assert (co.name, co.is_active) == ("Alo Foods", False)
    c.post(f"/companies/{co.pk}/edit/", {"name": "Alo Foods Ltd"})  # editing keeps it inactive
    co.refresh_from_db()
    assert co.is_active is False


def test_web_tenant_isolation(owner_a, tenant_b):
    other = company(tenant_b, "Theirs")
    c = web(owner_a)
    assert "Theirs" not in c.get("/companies/").content.decode()
    assert c.get(f"/companies/{other.pk}/edit/").status_code == 404
    assert c.post(f"/companies/{other.pk}/active/", {"active": "0"}).status_code == 404
    other.refresh_from_db()
    assert other.is_active


def test_web_toggle_requires_post(owner_a, tenant_a):
    co = company(tenant_a, "Alo")
    assert web(owner_a).get(f"/companies/{co.pk}/active/").status_code == 405


def test_home_prompts_to_add_first_company(owner_a):
    html = web(owner_a).get("/").content.decode()
    assert "/companies/new/" in html
