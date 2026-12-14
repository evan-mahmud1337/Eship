from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.core.exceptions import ValidationError
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _

from apps.accounts import services
from apps.accounts.models import Role, User
from apps.catalog import services as catalog_services
from apps.catalog.models import Principal

from .decorators import management_view
from .forms import LoginForm, PrincipalForm, StaffForm


class LoginView(auth_views.LoginView):
    template_name = "webadmin/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


@management_view
def home(request):
    staff = User.tenant_objects.filter(is_active=True)
    company_count = Principal.objects.filter(is_active=True).count()
    sr_count = staff.filter(role=Role.SR).count()

    def step(icon, title, text, done=None, url=None, action=None):
        state = "soon" if done is None else ("done" if done else "todo")
        return {"icon": icon, "title": title, "text": text, "state": state, "url": url, "action": action}

    # Set-up checklist; steps from later slices show as "coming soon" until they exist.
    steps = [
        step("i-building", _("Add your companies"), _("The companies whose products you sell."),
             done=company_count > 0, url=reverse("web:company-new" if not company_count else "web:companies"),
             action=_("Add company")),
        step("i-box", _("Add products and prices"), _("Each company's products with their current price.")),
        step("i-store", _("Add routes and shops"), _("Your beats, and the shops on each one.")),
        step("i-users", _("Add an SR"), _("They book orders on the mobile app, even offline."),
             done=sr_count > 0, url=reverse("web:staff-new" if not sr_count else "web:staff"),
             action=_("Add staff")),
    ]
    return render(request, "webadmin/home.html", {
        "nav": "home",
        "staff_count": staff.count(),
        "sr_count": sr_count,
        "company_count": company_count,
        "steps": steps,
        "steps_done": sum(s["state"] == "done" for s in steps),
    })


@management_view
def staff_list(request):
    users = User.tenant_objects.order_by("-is_active", "role", "name")
    return render(request, "webadmin/staff_list.html", {"users": users, "nav": "staff"})


@management_view
def staff_create(request):
    form = StaffForm(request.POST or None, actor=request.user)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        messages.success(request, _("%(name)s has been added. They can now log in with their mobile number.")
                         % {"name": user.name})
        return redirect("web:staff")
    return render(request, "webadmin/staff_form.html", {"form": form, "is_new": True, "nav": "staff"})


@management_view
def staff_edit(request, pk):
    target = get_object_or_404(User.tenant_objects, pk=pk)
    try:
        services.check_can_edit(request.user, target)
    except ValidationError as e:
        messages.error(request, " ".join(e.messages))
        return redirect("web:staff")
    form = StaffForm(request.POST or None, actor=request.user, instance=target)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Changes saved."))
        return redirect("web:staff")
    return render(request, "webadmin/staff_form.html", {"form": form, "is_new": False, "target": target, "nav": "staff"})


@management_view
def staff_set_active(request, pk):
    """POST active=1|0. With HTMX, returns the updated table row; otherwise redirects."""
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    target = get_object_or_404(User.tenant_objects, pk=pk)
    active = request.POST.get("active") == "1"
    error = None
    try:
        services.check_set_active(request.user, target, active)
        target.is_active = active
        target.save(update_fields=["is_active", "updated_at"])
    except ValidationError as e:
        error = " ".join(e.messages)
    if request.headers.get("HX-Request"):
        return render(request, "webadmin/_staff_row.html", {"u": target, "row_error": error})
    if error:
        messages.error(request, error)
    return redirect("web:staff")


# --- Companies (principals) -------------------------------------------------------

@management_view
def company_list(request):
    companies = Principal.objects.order_by("-is_active", "name")
    return render(request, "webadmin/company_list.html", {"companies": companies, "nav": "companies"})


@management_view
def company_create(request):
    form = PrincipalForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        company = form.save()
        messages.success(request, _("%(name)s has been added.") % {"name": company.name})
        return redirect("web:companies")
    return render(request, "webadmin/company_form.html", {"form": form, "is_new": True, "nav": "companies"})


@management_view
def company_edit(request, pk):
    company = get_object_or_404(Principal.objects, pk=pk)
    form = PrincipalForm(request.POST or None, instance=company)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Changes saved."))
        return redirect("web:companies")
    return render(request, "webadmin/company_form.html",
                  {"form": form, "is_new": False, "target": company, "nav": "companies"})


@management_view
def company_set_active(request, pk):
    """POST active=1|0. With HTMX, returns the updated table row; otherwise redirects."""
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    company = get_object_or_404(Principal.objects, pk=pk)
    catalog_services.save_principal(name=company.name, is_active=request.POST.get("active") == "1",
                                    instance=company)
    if request.headers.get("HX-Request"):
        return render(request, "webadmin/_company_row.html", {"c": company})
    return redirect("web:companies")
