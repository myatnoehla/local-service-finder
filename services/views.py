import os
import json
from django.shortcuts import render, HttpResponse
from django.contrib import messages
from django.shortcuts import redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from common.admin_restricted import admin_role_required,provider_role_required
from services.models import Service
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from .forms import ServiceForm , ProviderServiceForm
from .models import ProviderService , ServiceProvider, Review, EMBEDDING_MODEL
from accounts.models import User
from common.choices import USER_ROLE
from django.db.models import Prefetch
from pgvector.django import CosineDistance
from common.db_transition import with_transaction
from common.utils import restore_query_params
from django_celery_beat.models import PeriodicTask, IntervalSchedule
from .models import Booking
@login_required #requires user to be logged in
@admin_role_required(redirect_url='index') #only admin can access this view if not admin redirect to index
def admin_services_view(request):
    query = request.GET.get('q', '')
    is_featured = request.GET.get('is_featured', '')
    service_list = Service.objects.all().order_by("-updated_at")
    if query:
        service_list = service_list.filter(name__icontains=query)
    if is_featured:
        service_list = service_list.filter(is_featured=is_featured)

    paginator = Paginator(service_list, 10)  # 10 per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'query': query,
        "is_featured":is_featured,
        'get_params': restore_query_params(request), 
    }
    return render(request, 'admin_panel/services/index.html', context)

@login_required
@admin_role_required(redirect_url='index')
@with_transaction(fallback_url_name='admin-add-service')
def admin_add_service(request):
    if request.method == 'POST':
        form = ServiceForm(request.POST, request.FILES)
        if form.is_valid():
            service = form.save()
            messages.success(request, f'Service "{service.name}" has been added successfully.')
            return redirect('admin-services')
    else:
        form = ServiceForm()
    return render(request, 'admin_panel/services/add_edit_service.html', {'form': form, 'is_edit': False})

@login_required
@admin_role_required(redirect_url='index')
@with_transaction(fallback_url_name='admin-edit-service')
def admin_edit_service(request, pk):
    service = get_object_or_404(Service, pk=pk)
    old_img = service.service_img
    if request.method == 'POST':
        form = ServiceForm(request.POST, request.FILES, instance=service)
        if form.is_valid():
            service_img = form.cleaned_data['service_img']
            if service_img and old_img and service_img != old_img and old_img.name:  # check file exists
                # Only delete if old image exists
                if os.path.isfile(old_img.path):
                    os.remove(old_img.path)
            form.save()
            messages.success(request, f'Service "{service.name}" has been updated successfully.')
            return redirect('admin-services')
    else:
        form = ServiceForm(instance=service)
    return render(request, 'admin_panel/services/add_edit_service.html', {'form': form, 'is_edit': True})

@login_required
@admin_role_required(redirect_url='index')
def admin_service_detail(request, pk):
    service = get_object_or_404(Service, pk=pk)
    return render(request, 'admin_panel/services/service_detail.html', {'service': service})

@login_required
@admin_role_required(redirect_url='index')
@require_POST
def admin_delete_service(request, service_id):
    service = get_object_or_404(Service, pk=service_id)
    # Check if service is linked to any providers
    if service.providerservice_set.exists():
        messages.error(
            request,
            f'Service "{service.name}" cannot be deleted because it is linked to one or more providers.'
        )
        return redirect('admin-services')

    # Safe to delete
    service.delete()
    messages.success(request, f'Service "{service.name}" has been deleted.')
    return redirect('admin-services')


@login_required
@provider_role_required(redirect_url='index')
@with_transaction(fallback_url_name='provider-services')
def provider_services(request):

    provider = get_object_or_404(ServiceProvider, user=request.user)

    if request.method == 'POST':
        form = ProviderServiceForm(request.POST, provider=provider)
        if form.is_valid():
            ps = form.save(commit=False)
            ps.provider = provider
            ps.save()
            messages.success(request, f'Service "{ps.service.name}" has been added successfully.')
            return redirect('provider-services')
    else:
        form = ProviderServiceForm(provider=provider)

    provider_services_list = ProviderService.objects.filter(provider=provider).order_by('-id')
    paginator = Paginator(provider_services_list, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'get_params': restore_query_params(request), 
        'form': form
    }
    return render(request, 'admin_panel/provider/provider_services.html', context)

@login_required
@provider_role_required(redirect_url='index')
@with_transaction(fallback_url_name='edit-provider-service')
def edit_provider_service(request, pk):
    ps = get_object_or_404(ProviderService, pk=pk, provider__user=request.user)

    if request.method == 'POST':
        form = ProviderServiceForm(instance=ps, data=request.POST)
        form.fields.pop('service', None)  # Remove service field
        if form.is_valid():
            ps.price_per_hour = form.cleaned_data['price_per_hour']
            ps.save()
            messages.success(request, f'Service "{ps.service.name}" has been updated successfully.')
            return redirect('provider-services')
    else:
        form = ProviderServiceForm(instance=ps)
        form.fields.pop('service', None)

    return render(request, 'admin_panel/provider/edit_provider_service.html', {
        'form': form,
        'provider_service': ps
    })


@login_required
@provider_role_required(redirect_url='index')
def delete_provider_service(request, pk):
    # Only allow the current provider to delete their own service
    ps = get_object_or_404(ProviderService, pk=pk, provider__user=request.user)
    has_active_bookings = Booking.objects.filter(
        provider=ps.provider,
        service=ps.service,
        status__in=[0, 1]  # Pending or Confirmed
    ).exists()
    if has_active_bookings:
        messages.error(
            request,
            f'Cannot delete service "{ps.service.name}" because it has active bookings.'
        )
        return redirect('provider-services')

    ps.delete()
    messages.success(request, f'Service "{ps.service.name}" has been deleted successfully.')
    return redirect('provider-services')

from django.db.models import Count, Case, When, IntegerField
# service list on user side view
def service_list(request):
    query = request.GET.get('q', '')
    # Get limit from env (default = 10)
    popular_limit = int(os.getenv("POPULAR_LIMIT", 10))

    # Annotate booking count and a "most popular" flag
    service_list = Service.objects.all().annotate(
        booking_count=Count('booking'),
        is_most_popular_db=Case(
            When(booking_count__gte=popular_limit, then=1),
            default=0,
            output_field=IntegerField()
        )
    ).order_by('-is_featured', '-is_most_popular_db', '-updated_at')
    if query:
        service_list = service_list.filter(name__icontains=query)

    paginator = Paginator(service_list, 9)  # 9 per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'query': query,
        'get_params': restore_query_params(request), 
    }
    return render(request,'services/index.html',context)

def service_detail(request, pk):
    service = get_object_or_404(Service, pk=pk)

    # Base queryset: only active and verified providers for this service
    provider_services = ProviderService.objects.filter(
        service=service,
        provider__user__is_active=True,
        provider__verification_status=1
    ).select_related('provider', 'provider__user').order_by('-provider__rating')

    # Optional search by provider name
    query = request.GET.get('q', '')
    if query:
        provider_services = provider_services.filter(provider__user__name__icontains=query)

    # Optional near-by search if lat/lon present
    lat = request.GET.get('lat')
    lon = request.GET.get('lon')
    if lat and lon:
        try:
            user_location = Point(float(lon), float(lat), srid=4326)
            provider_services = provider_services.annotate(
                distance=Distance('provider__location', user_location)
            ).order_by('distance')  # closest first
        except ValueError:
            pass  # ignore invalid lat/lon

    # Pagination
    paginator = Paginator(provider_services, 4)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'query': query,
        'service': service,
        'get_params': restore_query_params(request),  # <--- used in template
    }

    return render(request, 'services/detail.html', context)

from django.contrib.gis.geos import Point
from django.contrib.gis.db.models.functions import Distance
from urllib.parse import urlencode

def provider_list(request):
    query = request.GET.get('q', '')
    vector_q = request.GET.get('s', '')

    # Start with all verified providers
    providers_list = User.objects.filter(
        role=USER_ROLE.Provider,
        is_active=True,
        serviceprovider__verification_status=1
    ).select_related('serviceprovider').prefetch_related(
        Prefetch(
           'serviceprovider__services',
           queryset=ProviderService.objects.select_related('service')
        )
    )

    # Keyword search
    if query:
        providers_list = providers_list.filter(name__icontains=query)

    # Semantic vector search
    if vector_q:
        vector_embedding = EMBEDDING_MODEL.encode(vector_q)
        providers_list = providers_list.alias(
            vector_distance=CosineDistance('serviceprovider__embedding', vector_embedding)
        ).filter(vector_distance__lt=0.7)

    # Location-based distance
    lat = request.GET.get('lat')
    lon = request.GET.get('lon')
    if lat and lon:
        user_location = Point(float(lon), float(lat), srid=4326)
        providers_list = providers_list.annotate(
            geo_distance=Distance('serviceprovider__location', user_location)
        )

    # Final ordering
    if vector_q and lat and lon:
        providers_list = providers_list.order_by('vector_distance', 'geo_distance')
    elif vector_q:
        providers_list = providers_list.order_by('vector_distance')
    elif lat and lon:
        providers_list = providers_list.order_by('geo_distance')

    # Pagination
    paginator = Paginator(providers_list, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'query': query,
        'get_params': restore_query_params(request),  # <--- used in template
    }
    return render(request, 'providers/index.html', context)

from django.shortcuts import get_object_or_404, render
from accounts.models import User
from services.models import ProviderService, Review

def provider_detail(request, pk):
    # Get the provider user along with their serviceprovider info
    provider = get_object_or_404(
        User.objects.select_related('serviceprovider'),
        role=USER_ROLE.Provider,
        id=pk,
        is_active=True  # only active providers
    )

    # Get the approved ProviderServices (related services)
    services = ProviderService.objects.filter(
        provider=provider.serviceprovider
    ).select_related('service')

    # Get reviews for this provider with reviewer info
    reviews = Review.objects.filter(
        provider=provider.serviceprovider
    ).select_related('user', 'booking').order_by('-rating')

    paginator = Paginator(reviews, 5)  # 5 reviews per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    context = {
        'provider': provider,
        'services': services,
        'page_obj': page_obj,
        'get_params': restore_query_params(request),
    }

    return render(request, 'providers/detail.html', context)

@login_required
@require_POST
@admin_role_required(redirect_url='index')
def toggle_featured(request, pk):
    service = get_object_or_404(Service, pk=pk)
    service.is_featured = not service.is_featured
    service.save()
    messages.success(request, f'Service "{service.name}" featured status updated.')

    # Redirect to admin services list
    return redirect('admin-services')

@login_required
@admin_role_required(redirect_url='index')
def toggle_user_status(request, pk):
    user = get_object_or_404(User, pk=pk)

    # Prevent admin from deactivating themselves
    if user == request.user:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect("admin-user-management")

    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])
    messages.success(
        request,
        f"User {user.name} is now {'Active' if user.is_active else 'Inactive'}."
    )
    return redirect("admin-user-management")

def schedul_task(request):
    schedule, _ = IntervalSchedule.objects.get_or_create(
        every=30,
        period=IntervalSchedule.SECONDS,
    )

    task, created = PeriodicTask.objects.get_or_create(
        name='Near & Expire booking schedule',
        defaults={
            'interval': schedule,
            'task': 'services.tasks.send_booking_notifications',
            'args': json.dumps([]),
        }
    )

    if created:
        return HttpResponse("Task Scheduled Successfully")
    else:
        return HttpResponse("Task Already Exists")