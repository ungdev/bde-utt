from django.shortcuts import redirect, render
from django.contrib.auth import logout
from django.utils.http import url_has_allowed_host_and_scheme
from bde.env import EnvConfig
from utils.views import common_data

env = EnvConfig()


def admin_redirect_view(request):
    return redirect(f"/{env.ADMIN_URL}")


def admin_logout(request):
    if request.user.is_authenticated:
        logout(request)
    next_url = request.GET.get("next", "/")
    if not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = "/"
    return redirect(next_url)


def legals(request):
    return render(
        request,
        "legals.html",
        {
            **common_data(request)
        },
    )


def privacy(request):
    return render(
        request,
        "privacy.html",
        {
            **common_data(request)
        },
    )
