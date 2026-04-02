from urllib.parse import urlencode

def restore_query_params(request, exclude_keys=None):
    """
    Returns a URL-encoded query string preserving all GET parameters
    except those in exclude_keys (default: ['page']).
    """
    if exclude_keys is None:
        exclude_keys = ['page']

    query_params = {}
    for key, values in request.GET.lists():
        if key not in exclude_keys:
            query_params[key] = values[-1]

    return urlencode(query_params)

from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.core.mail import EmailMessage
from django.urls import reverse
from django.template.loader import render_to_string
import os

def send_verification_email(request, user):
    token = default_token_generator.make_token(user)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    verification_link = request.build_absolute_uri(
        reverse('verify_email', kwargs={'uidb64': uid, 'token': token})
    )

    subject = 'Verify your account'
    from_email = os.getenv('EMAIL_HOST_USER')
    recipient_list = [user.email]

    context = {
        'user': user,
        'verification_link': verification_link,
    }

    # Render HTML template
    html_content = render_to_string('emails/email_verification.html', context)

    email = EmailMessage(subject, html_content, from_email, recipient_list)
    email.content_subtype = "html"  # ✅ set content type to HTML
    email.send()

import os
import requests
import logging
import json

logger = logging.getLogger(__name__)

def validate_email_with_zerobounce(email: str) -> dict:
    """
    Validate an email using ZeroBounce API.
    Returns a dict:
    {
        "success": bool,
        "status": str,    # valid, invalid, catch-all, unknown, spamtrap, abuse, error
        "message": str    # human-readable message
    }
    """
    api_key = os.getenv("ZEROBOUNCE_API_KEY")
    if not api_key:
        msg = "ZeroBounce API key not configured."
        logger.error(msg)
        return {"success": False, "status": "error", "message": msg}

    api_url = f"https://api.zerobounce.net/v2/validate?api_key={api_key}&email={email}"

    try:
        response = requests.get(api_url, timeout=10)
        response.raise_for_status()
        result = response.json()

        # Log full JSON for debugging
        logger.exception("ZeroBounce response: %s", json.dumps(result, indent=2))

        # Handle API-level errors
        if "error" in result:
            msg = result["error"]
            logger.error("ZeroBounce API error: %s", msg)
            return {"success": False, "status": "error", "message": msg}

        status = result.get("status", "unknown")

        if status == "valid":
            return {"success": True, "status": status, "message": "Email is valid."}
        else:
            return {
                "success": False,
                "status": status,
                "message": f"Email is {status}. It doesn't exist in actual email server."
            }

    except requests.exceptions.RequestException as e:
        msg = f"API request failed: {e}"
        logger.error(msg)
        return {"success": False, "status": "error", "message": msg}

# myapp/utils.py
def friendly_duration(delta):
    """
    Convert a timedelta or decimal hours into a user-friendly string.
    Examples:
        0.07 hours -> "4 min"
        1.5 hours  -> "1 hr 30 min"
    """
    # If delta is a float (hours)
    if isinstance(delta, (float, int)):
        total_minutes = int(round(delta * 60))
    else:
        # Assume timedelta
        total_minutes = int(delta.total_seconds() // 60)

    hours, minutes = divmod(total_minutes, 60)

    if hours > 0 and minutes > 0:
        return f"{hours} hr {minutes} min"
    elif hours > 0:
        return f"{hours} hr"
    elif minutes > 0:
        return f"{minutes} min"
    return "0 min"





