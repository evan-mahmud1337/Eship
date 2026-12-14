from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.core.exceptions import ValidationError
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _

from apps.accounts import services
from apps.accounts.models import Role, User

from .decorators import management_view
from .forms import LoginForm, StaffForm


class LoginView(auth_views.LoginView):
    template_name = "webadmin/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


@management_view
def home(request):
    staff = User.tenant_objects.filter(is_active=True)
    return render(request, "webadmin/home.html", {
        "nav": "home",
        "staff_count": staff.count(),
        "sr_count": staff.filter(role=Role.SR).count(),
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
