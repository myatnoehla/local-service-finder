from django.shortcuts import render , redirect
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from services.models import ServiceProvider, Service, Booking , ProviderService
from django.shortcuts import get_object_or_404
from django.contrib import messages
from .forms import BookingForm
from django.core.paginator import Paginator
from common.choices import USER_ROLE
from django.utils.dateparse import parse_datetime
from django.utils import timezone
from django.urls import reverse
from django.http import HttpResponseRedirect
from django.utils.dateparse import parse_date
from common.admin_restricted import admin_role_required, user_role_required, provider_role_required , user_or_provider_role_required
from common.db_transition import with_transaction
from django.utils import timezone
from django.db.models import Case, When, Value, IntegerField
from common.utils import restore_query_params
from services.models import Notification
# Create your views here.
@login_required
@user_role_required(redirect_url='index')
def booking_view(request):
    today = timezone.localdate()
    # Base queryset (only current user's bookings)
    bookings = Booking.objects.filter(user=request.user)

    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')

    if date_from:
        bookings = bookings.filter(preferred_time__date__gte=parse_date(date_from))
    if date_to:
        bookings = bookings.filter(preferred_time__date__lte=parse_date(date_to))

    status = request.GET.get('status')
    if status and status.isdigit():
        bookings = bookings.filter(status=int(status))

    # Order by form today and future first, then past
    bookings = bookings.annotate(
        is_future=Case(
            When(preferred_time__date__gte=today, then=Value(0)),
            output_field=IntegerField()
        )
    ).order_by('is_future', 'preferred_time')

    paginator = Paginator(bookings, 9)  # 9 per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'booking/booking_list.html', {'page_obj': page_obj, 'status_choices': Booking.STATUS_CHOICES , 'get_params':restore_query_params(request, exclude_keys=['page'])})

@login_required
@user_role_required(redirect_url='index')
def user_booking_history(request):
    user = request.user

    # Completed bookings for the logged-in user
    bookings = (
        Booking.objects.filter(user=user, status=2)
        .select_related("service", "provider__user")
    )

    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")

    if date_from:
        bookings = bookings.filter(preferred_time__date__gte=parse_date(date_from))
    if date_to:
        bookings = bookings.filter(preferred_time__date__lte=parse_date(date_to))

    bookings = bookings.order_by("-preferred_time")
    # Pagination
    paginator = Paginator(bookings, 9)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    get_params = request.GET.copy()
    if 'page' in get_params:
        get_params.pop('page')

    return render(
        request, "booking/user_booking_history.html", {"page_obj": page_obj, 'get_params': get_params.urlencode(),}
    )

@login_required
@user_role_required(redirect_url='index')
@with_transaction(fallback_url_name='booking-create')
def booking_create_view(request, provider_id):
    provider = get_object_or_404(ServiceProvider, user__id=provider_id)
    next_url = request.GET.get('next') or request.POST.get('next')
    next_id = request.GET.get('next_id') or request.POST.get('next_id')

    if request.method == 'POST':
        service_id = request.POST.get('service_id')
    else:
        service_id = request.GET.get('service')

    if not service_id:
        messages.error(request, "Service not selected.")
        return redirect('provider-detail', pk=provider.id)

    service = get_object_or_404(Service, id=service_id)
    provider_service = get_object_or_404(ProviderService, provider=provider, service=service)

    if request.method == 'POST':
        notes = request.POST.get('notes')
        location = request.POST.get('location')
        preferred_time_str = request.POST.get('preferred_time')
        errors = []

        if not location:
            errors.append("Location is required.")

        preferred_time = parse_datetime(preferred_time_str)
        if preferred_time is None:
            errors.append("Invalid date format.")
        else:
            preferred_time = timezone.make_aware(preferred_time) if timezone.is_naive(preferred_time) else preferred_time
            if preferred_time < timezone.now():
                errors.append("Preferred time cannot be in the past.")

        # Rule 1: Same user cannot double-book same slot
        if Booking.objects.filter(user=request.user, service=service, preferred_time=preferred_time).exists():
            errors.append("You already have a booking for this service at this time.")

        # Rule 2: Provider cannot double-confirm
        if Booking.objects.filter(provider=provider, service=service, preferred_time=preferred_time, status=1).exists():
            errors.append("This time slot is no longer available (provider already confirmed).")

        if errors:
            for e in errors:
                messages.error(request, e)
            return render(request, 'booking/create_booking.html', {
                'provider': provider,
                'service': service,
                'provider_service': provider_service,
                'next_url': next_url,
                'notes': notes,
                'location': location,
                'preferred_time': preferred_time_str,
            })

        Booking.objects.create(
            user=request.user,
            provider=provider,
            service=service,
            notes=notes,
            location=location,
            preferred_time=preferred_time,
        )
        messages.success(request, "Booking created successfully.")
        if next_url == "provider-detail" and next_id:
            return redirect('provider-detail', pk=next_id)
        else:
            return redirect('service-detail', pk=next_id)
    now = timezone.localtime().strftime("%Y-%m-%dT%H:%M")
    return render(request, 'booking/create_booking.html', {
        'provider': provider,
        'service': service,
        'provider_service': provider_service,
        'next_url': next_url,
        'min_time': now,
    })

@login_required
@user_role_required(redirect_url='index')
def booking_detail(request, pk):
    booking = get_object_or_404(Booking, pk=pk, user=request.user)
    # ensures user can only view their own bookings
    provider_service = get_object_or_404(
        ProviderService,
        provider=booking.provider,
        service=booking.service
    )

    return render(request, "booking/booking_detail.html", {
        "booking": booking,
        "provider_service": provider_service
    })

@login_required
@user_role_required(redirect_url='index')
@with_transaction(fallback_url_name='booking-edit')
def booking_edit(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user, status=0)
    if request.method == "POST":
        form = BookingForm(request.POST, instance=booking)
        if form.is_valid():
            form.save()
            messages.success(request, "Booking updated successfully.")
            return redirect("booking")
    else:
        form = BookingForm(instance=booking)
    return render(request, "booking/booking_edit.html", {"form": form})

@login_required
@user_or_provider_role_required(redirect_url='index')
@with_transaction(fallback_url_name='booking-cancel')
def booking_cancel(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)

    # Only allow cancellation if pending/confirmed
    if booking.status != 0 and booking.status != 1:
        messages.error(request, "This booking cannot be canceled.")

    if request.method == 'POST':
        reason = request.POST.get('reason', '').strip()
        if not reason:
            messages.error(request, "Please provide a reason for cancellation.")
            return redirect('booking-detail', booking_id=booking.id)

        # Update booking
        booking.status = 4 if request.user.role == USER_ROLE.Provider else 3
        booking.cancellation_reason = reason
        booking.save()

        messages.success(request, "Booking canceled successfully.")
        page = request.POST.get('page', 1)
        if request.user.role == USER_ROLE.Provider:
           return HttpResponseRedirect(f"{reverse('provider-booking')}?page={page}")
        return HttpResponseRedirect(f"{reverse('booking')}?page={page}")

    if request.user.role == USER_ROLE.Provider:
        return redirect('provider-booking')
    return redirect('booking-detail', booking_id=booking.id)

@login_required
@provider_role_required(redirect_url='index')
def provider_booking_view(request):
    # Ensure the user is a provider
    try:
        provider = request.user.serviceprovider
    except ServiceProvider.DoesNotExist:
        messages.error(request, "You are not a provider.")
        return redirect('home')

    today = timezone.localdate()
    bookings = Booking.objects.filter(provider=provider)

    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")

    # Apply date filters
    if date_from:
        bookings = bookings.filter(preferred_time__date__gte=parse_date(date_from))
    if date_to:
        bookings = bookings.filter(preferred_time__date__lte=parse_date(date_to))

    status = request.GET.get('status')
    if status and status.isdigit():
        bookings = bookings.filter(status=int(status))

    # Order by form today and future first, then past
    bookings = bookings.annotate(
        is_future=Case(
            When(preferred_time__date__gte=today, then=Value(0)),
            default=Value(1),
            output_field=IntegerField()
        )
    ).order_by('is_future', 'preferred_time')

    paginator = Paginator(bookings, 9)  # 9 per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'booking/provider_booking_list.html', {'page_obj': page_obj , 'status_choices': Booking.STATUS_CHOICES, 'get_params':restore_query_params(request, exclude_keys=['page']) })

@login_required
@provider_role_required(redirect_url='index')
def provider_booking_history(request):
    provider = ServiceProvider.objects.get(user=request.user)

    # Completed bookings for this provider
    bookings = (
        Booking.objects.filter(provider=provider, status=2)
        .select_related("service", "user")
    )

    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")

    if date_from:
        bookings = bookings.filter(preferred_time__date__gte=parse_date(date_from))
    if date_to:
        bookings = bookings.filter(preferred_time__date__lte=parse_date(date_to))

    bookings = bookings.order_by("-preferred_time")
    # Pagination
    paginator = Paginator(bookings, 9)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    get_params = request.GET.copy()
    if 'page' in get_params:
        get_params.pop('page')

    return render(
        request, "booking/provider_booking_history.html", {"page_obj": page_obj, 'get_params': get_params.urlencode()}
    )

@login_required
@provider_role_required(redirect_url='index')
@with_transaction(fallback_url_name='provider-booking-update-status')
def provider_booking_update_status(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, provider=request.user.serviceprovider)

    if request.method == "POST":
        new_status = int(request.POST.get('status'))
        booking.status = new_status

        if new_status == 1:  # Confirmed
            booking.generate_start_code()  # auto-generate START_**** code
        else:
            booking.verification_code = None

        booking.save(update_fields=["status", "verification_code"])
        messages.success(request, "Booking status updated successfully.")

        page = request.POST.get('page', 1)
        return HttpResponseRedirect(f"{reverse('provider-booking')}?page={page}")

    return redirect('provider-booking')

@login_required
@provider_role_required(redirect_url='index')
@with_transaction(fallback_url_name='active-service')
def active_service(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, provider__user=request.user)
    page = request.GET.get("page") or request.POST.get("page") or 1
    if request.method == "POST":
        if "start" in request.POST and not booking.start_time:
            entered_code = request.POST.get("verification_code")
            if entered_code and booking.verification_code == entered_code and entered_code.startswith("START_"):
                booking.start_time = timezone.now()
                booking.generate_end_code()  # auto-generate next END_**** code
                booking.save(update_fields=["start_time", "verification_code"])

                Notification.objects.create(
                    user=booking.user,
                    booking=booking,
                    message=f"🟢 Service '{booking.service.name}' has started."
                )
                messages.success(request, "Service started. Ask user for the end code at completion.")
            else:
                messages.error(request, "Invalid start code.")
        elif "end" in request.POST and booking.start_time and not booking.end_time:
            entered_code = request.POST.get("verification_code")
            if entered_code and booking.verification_code == entered_code and entered_code.startswith("END_"):
                booking.end_time = timezone.now()
                booking.status = 2  # completed
                booking.verification_code = None  #  clear after finish
                booking.save(update_fields=["end_time", "status", "verification_code"])

                Notification.objects.create(
                    user=booking.user,
                    booking=booking,
                     message=f"🔴 Service '{booking.service.name}' has been completed."
                )
                messages.success(request, "Service completed successfully.")
            else:
                messages.error(request, "Invalid end code.")
        # After POST, reload the page to show updated buttons/info
        return redirect(f"{reverse('active-service', args=[booking.id])}?page={page}")

    return render(request, "booking/active_service.html", {"booking": booking , "page": page})

@login_required
@admin_role_required(redirect_url='index')
def admin_booking_view(request):
    bookings = Booking.objects.all()

    # Date filters
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")

    if date_from:
        bookings = bookings.filter(preferred_time__date__gte=parse_date(date_from))
    if date_to:
        bookings = bookings.filter(preferred_time__date__lte=parse_date(date_to))

    # Status filter
    status = request.GET.get("status")
    if status and status.isdigit():
        bookings = bookings.filter(status=int(status))

    # Ordering & pagination
    bookings = bookings.order_by("preferred_time")
    paginator = Paginator(bookings, 9)  # 9 per page
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "booking/admin_booking_list.html",  # new template for admins
        {
            "page_obj": page_obj,
            "status_choices": Booking.STATUS_CHOICES,
            'get_params':restore_query_params(request, exclude_keys=['page'])
        },
    )

@login_required
@admin_role_required(redirect_url='index')
def admin_booking_detail(request, pk):
    booking = get_object_or_404(Booking, pk=pk)

    provider_service = get_object_or_404(
        ProviderService,
        provider=booking.provider,
        service=booking.service
    )

    return render(request, "booking/admin_booking_detail.html", {
        "booking": booking,
        "provider_service": provider_service
    })
