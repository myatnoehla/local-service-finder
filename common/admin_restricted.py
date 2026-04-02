from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from functools import wraps
from common.choices import USER_ROLE
from django.contrib import messages


def role_required(required_roles, redirect_url='index'):
    """
    A decorator to restrict access to views based on one or more roles.
    Usage:
        @role_required(USER_ROLE.Admin)
        def admin_dashboard(request): ...

        @role_required([USER_ROLE.Admin, USER_ROLE.User])
        def some_view(request): ...
    """
    if not isinstance(required_roles, (list, tuple, set)):
        required_roles = [required_roles]  # allow single role too

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if request.user.role not in required_roles:
                messages.error(request, "You do not have permission to access this page.")
                return redirect(redirect_url)
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator



# Shortcuts for convenience
admin_role_required = lambda redirect_url='index': role_required(USER_ROLE.Admin, redirect_url)
provider_role_required = lambda redirect_url='index': role_required(USER_ROLE.Provider, redirect_url)
user_role_required = lambda redirect_url='index': role_required(USER_ROLE.User, redirect_url)
user_or_provider_role_required = lambda redirect_url='index': role_required([USER_ROLE.User, USER_ROLE.Provider], redirect_url)