from django.http import HttpRequest, HttpResponse
from inertia import render


def home(request: HttpRequest):
    """Landing page: hero, features, footer."""
    return render(request, "Home", {})


def forbidden(request: HttpRequest, exception=None) -> HttpResponse:
    response = render(request, "Errors/Forbidden", {})
    response.status_code = 403
    return response
