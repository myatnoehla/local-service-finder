from common.choices import USER_ROLE
from services.models import ServiceProvider
from accounts.models import USER_ROLE
from services.models import Service, Notification
def user_roles(request):
    return {
        'USER_ROLE': USER_ROLE,
    }


def provider_request_counts(request):
    if request.user.is_authenticated and request.user.role == USER_ROLE.Admin:
        pending_count = ServiceProvider.objects.filter(verification_status=0).count()
        rejected_count = ServiceProvider.objects.filter(verification_status=2).count()
        return {
            'pending_count': pending_count,
            'rejected_count': rejected_count,
        }
    return {}

def get_services_and_providers(request):
    services = Service.objects.all().order_by('-is_featured', '-updated_at')[:5]
    approved_providers = ServiceProvider.objects.filter(
        verification_status=1,
        user__is_active=True
    ).order_by('-rating')[:5]
    return {
        'explore_services': services,
        'explore_providers': approved_providers,
    }


def unread_notifications_count(request):
    if request.user.is_authenticated:
        count = Notification.objects.filter(user=request.user, is_read=False).count()
        return {'unread_count': count}
    return {}

from django.conf import settings
def env_settings(request):
    return {
        'NEED_VERIFICATION': settings.NEED_VERIFICATION
    }