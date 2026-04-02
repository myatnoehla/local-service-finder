from django.shortcuts import render
from services.models import Service,ProviderService
from accounts.models import  User
from common.choices import USER_ROLE
from django.db.models import Prefetch
from services.models import Review
from django.db.models import Count, Case, When, IntegerField
import os
# Create your views here.
def index(request):
      # Get limit from env (default = 10)
    popular_limit = int(os.getenv("POPULAR_LIMIT", 10))
    service_list = Service.objects.all().annotate(
        booking_count=Count('booking'),
        is_most_popular_db=Case(
            When(booking_count__gte=popular_limit, then=1),
            default=0,
            output_field=IntegerField()
        )
    ).order_by('-is_featured', '-is_most_popular_db', '-updated_at')

    providers = User.objects.filter(
        role=USER_ROLE.Provider,
        is_active=True,
        serviceprovider__verification_status=1
    ).select_related('serviceprovider').prefetch_related(
        Prefetch(
           'serviceprovider__services',  # related_name from ProviderService
            queryset=ProviderService.objects.select_related('service')  # get Service objects too
        )
    )

    services = Service.objects.all()
    top_reviews = Review.objects.filter(rating__gte=4).order_by('-updated_at')[:5]

    return render(request, 'core/index.html' , {
        "services": services,
        "featured_services": service_list,
        "providers": providers,
        "top_reviews": top_reviews,
    })

def terms_and_conditions(request):
    return render(request,'core/terms_and_conditions.html')