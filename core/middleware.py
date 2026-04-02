from django.shortcuts import render
from django.http import Http404
from django.contrib import messages
from django.conf import settings
from django.utils.encoding import force_str  # <--- important

class Force404Middleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            response = self.get_response(request)
        except Http404:
            return render(request, '404.html', status=404)

        # If response is already a 404 from URLconf
        if response.status_code == 404:
            return render(request, '404.html', status=404)

        return response


class LoginRequiredMessageMiddleware:
    """
    Adds a message only when user is redirected by @login_required
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        try:
            login_url = force_str(settings.LOGIN_URL)

            # Check: is this a redirect to login WITH a "next" param?
            if (
                response.status_code in (301, 302)
                and hasattr(response, "url")
                and response.url.startswith(login_url)
                and "next=" in response.url  # <-- only when login_required triggers
            ):
                messages.warning(request, "Please login first to access this.")
        except Exception:
            pass  # ignore edge cases

        return response
