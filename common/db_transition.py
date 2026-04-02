from functools import wraps
from django.db import transaction
from django.contrib import messages
from django.shortcuts import redirect
import logging

logger = logging.getLogger(__name__)

def with_transaction(fallback_url_name="index", show_error=False):
    """
    Decorator: Run the view inside a DB transaction.
    If any error occurs, rollback and show error message.
    - Logs full exception.
    - Optionally shows error message to user.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(request, *args, **kwargs):
            try:
                with transaction.atomic():
                    return func(request, *args, **kwargs)
            except Exception as e:
                # Log error for debugging
                logger.exception("Transaction failed in view '%s': %s", func.__name__, str(e))

                # Show error to user (customizable)
                if show_error:
                    messages.error(request, f"Error: {str(e)}")
                else:
                    messages.error(request, "Something went wrong! Please try again.")

                return redirect(fallback_url_name)
        return wrapper
    return decorator
