from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import LoginForm,RegisterForm,CustomPasswordResetForm,CustomSetPasswordForm,ProviderRegisterForm
from services.forms import ServiceProviderForm
from django.contrib.auth.views import PasswordResetView
from django.contrib.auth.views import PasswordResetConfirmView
from django.contrib.auth.decorators import login_required
from datetime import date
from common.admin_restricted import admin_role_required,user_role_required,provider_role_required,role_required
from .forms import ProfileForm, ProviderProfileForm,ReviewForm
from services.models import ServiceProvider, ProviderService , Notification
from common.choices import USER_ROLE
from django.contrib.auth.hashers import check_password
from .models import User
from django.core.paginator import Paginator
from django.shortcuts import redirect, get_object_or_404
from services.models import Service , Booking
from django.db.models import Count, Q
from django.utils import timezone
from services.models import Review
from geopy.geocoders import Nominatim
from common.db_transition import with_transaction
from common.utils import restore_query_params
from django.utils.http import url_has_allowed_host_and_scheme
from common.utils import send_verification_email,validate_email_with_zerobounce
import os
from django.conf import settings

@with_transaction(fallback_url_name='register')
def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password1'])

            if settings.NEED_VERIFICATION:
                # check email validity using reusable ZeroBounce validator (comment it because free is limited)
                validation = validate_email_with_zerobounce(user.email)
                if not validation["success"]:
                    messages.error(request, validation["message"])
                    return render(request, 'accounts/register.html', {'form': form})
                user.is_verified = False

            user.save()

            if settings.NEED_VERIFICATION:
             # ✅ store user id in session for resend
                request.session['pending_verification_user_id'] = user.id
                send_verification_email(request, user)
                messages.success(request, "Registration successful. Check your email to verify your account.")
                return redirect('login')

            messages.success(request, "Registration successful")
            return redirect('login')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})

from django.shortcuts import get_object_or_404
from django.utils.http import urlsafe_base64_decode
from django.contrib.auth.tokens import default_token_generator
def verify_email(request, uidb64, token):
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user and default_token_generator.check_token(user, token):
        user.is_verified = True
        user.save()

        # ✅ Delete session key after verification
        if 'pending_verification_user_id' in request.session:
            del request.session['pending_verification_user_id']

        messages.success(request, "Your email has been verified. You can now log in.")
        return redirect('login')
    else:
        messages.error(request, "Verification link is invalid or expired.")
        return redirect('login')

def resend_verification_view(request):
    user_id = request.session.get('pending_verification_user_id')

    if not user_id:
        messages.error(request, "No user found for resending verification email.")
        return redirect('register')

    user = get_object_or_404(User, id=user_id)

    if user.is_verified:
        messages.info(request, "Your account is already verified. Please log in.")
        return redirect('login')

    send_verification_email(request, user)
    messages.success(request, "A new verification email has been sent. Please check your inbox.")
    return redirect('login')

def login_view(request):
    next_url = request.GET.get('next')
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']

            try:
                user = User.objects.get(email=email)

                if settings.NEED_VERIFICATION:
                    if not user.is_verified:
                        messages.error(request, "Please verify your email before logging in.")
                        return redirect('login')

                if not user.is_active:
                    messages.error(request, "Your account is not active. Please wait for admin approval.")
                    return redirect('login')

                elif check_password(password, user.password):
                    login(request, user)
                    messages.success(request, "Login successful.")
                    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts=None):
                        return redirect(next_url)
                    if user.role == USER_ROLE.Admin:
                        return redirect('admin-home')
                    return redirect('/')
                else:
                    messages.error(request, "Invalid email or password.")
            except User.DoesNotExist:
                messages.error(request, "Invalid email or password.")
    else:
        form = LoginForm()

    return render(request, 'accounts/login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "logout success.")
    return redirect('/')

# for forgot password
from django.urls import reverse_lazy
class CustomPasswordResetView(PasswordResetView):
    template_name = 'accounts/forgot-password/password_reset.html'
    form_class = CustomPasswordResetForm
    success_url = reverse_lazy('password_reset_done')

    def form_valid(self, form):
        user_email = form.cleaned_data['email']

        # (comment it because free is limited)
        if settings.NEED_VERIFICATION:
            ## check email validity using reusable ZeroBounce validator
            validation = validate_email_with_zerobounce(user_email)
            if not validation["success"]:
                messages.error(self.request, validation["message"])
                return self.form_invalid(form)

        # store email and timestamp in session for cooldown
        self.request.session['password_reset_email'] = form.cleaned_data['email']
        self.request.session['password_reset_last_sent'] = timezone.now().isoformat()
        return super().form_valid(form)

from django.contrib.auth.views import PasswordResetDoneView
class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'accounts/forgot-password/password_reset_done.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        last_sent_iso = self.request.session.get('password_reset_last_sent')
        cooldown = 0
        if last_sent_iso:
            last_sent = timezone.datetime.fromisoformat(last_sent_iso)
            delta = timezone.now() - last_sent
            cooldown = max(0, 60 - int(delta.total_seconds()))
        context['cooldown'] = cooldown
        return context

class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/forgot-password/password_reset_confirm.html'
    form_class = CustomSetPasswordForm

from django.contrib.auth.forms import PasswordResetForm
from django.contrib import messages
from django.shortcuts import redirect
from datetime import timedelta
def resend_password_reset_email(request):
    email = request.session.get('password_reset_email')
    last_sent = request.session.get('password_reset_last_sent')

    if email:
        now = timezone.now()
        if last_sent:
            last_sent = timezone.datetime.fromisoformat(last_sent)
            if now < last_sent + timedelta(seconds=60):
                messages.error(request, "Please wait before resending the email.")
                return redirect('password_reset_done')

        # Send email
        form = PasswordResetForm({'email': email})
        if form.is_valid():
            form.save(
                request=request,
                email_template_name='accounts/forgot-password/password_reset_email.html'
            )
            # Store timestamp in session
            request.session['password_reset_last_sent'] = now.isoformat()
            messages.success(request, 'Password reset email sent again!')

    else:
        messages.error(request, 'No email found to resend.')

    return redirect('password_reset_done')

# for admin panel
@login_required
@admin_role_required(redirect_url='index')
def admin_home(request):
    # Basic counts
    services_count = Service.objects.count()
    users_count = User.objects.filter(role=USER_ROLE.User).count()
    providers_count = User.objects.filter(role=USER_ROLE.Provider).count()
    bookings_count = Booking.objects.count()

    # Provider verification status counts
    status_counts = ServiceProvider.objects.aggregate(
        pending=Count('id', filter=Q(verification_status=0)),
        approved=Count('id', filter=Q(verification_status=1)),
        rejected=Count('id', filter=Q(verification_status=2)),
    )

    context = {
        'services': services_count,
        'users': users_count,
        'providers': providers_count,
        'bookings': bookings_count,  # Placeholder for bookings count
        'providers_pending': status_counts.get('pending', 0),
        'providers_approved': status_counts.get('approved', 0),
        'providers_rejected': status_counts.get('rejected', 0),
    }
    return render(request, 'accounts/admin/index.html', context)

@login_required
@with_transaction(fallback_url_name='admin-profile')
def profile_view(request):
    is_provider = request.user.role == USER_ROLE.Provider
    form_class = ProviderProfileForm if is_provider else ProfileForm

    if request.method == 'POST':
        previous_email = request.user.email
        form = form_class(request.POST, request.FILES, instance=request.user)

        if form.is_valid():
            updated_email = form.cleaned_data.get('email')

            # ✅ Email uniqueness check
            if updated_email != previous_email:
                if User.objects.filter(email=updated_email).exclude(pk=request.user.pk).exists():
                    form.add_error('email', 'This email is already in use by another account.')
                    messages.error(request, "Please fix the errors below.")
                    return render(request, 'accounts/common/profile/profile.html', {
                        'form': form,
                        'is_provider': is_provider,
                    })

            # ✅ Handle clearing profile image
            if 'clear_profile_image' in request.POST:
                if request.user.profile_image:
                    request.user.profile_image.delete(save=False)
                request.user.profile_image = None

            # ✅ Save form but don’t commit immediately
            updated_user = form.save(commit=False)

            # ✅ Handle email verification reset
            if settings.NEED_VERIFICATION:
                if request.user.role != USER_ROLE.Admin and updated_email != previous_email:

                    # check email validity using reusable ZeroBounce validator (comment it because free is limited)
                    validation = validate_email_with_zerobounce(updated_email)
                    if not validation["success"]:
                        form.add_error('email', validation["message"])
                        messages.error(request, validation["message"])
                        return render(request, 'accounts/common/profile/profile.html', {
                            'form': form,
                            'is_provider': is_provider,
                        })

                    updated_user.is_verified = False
                    updated_user.save()

                    send_verification_email(request, updated_user)
                    logout(request)
                    messages.success(request, "Your email has been updated. Please verify it before logging in again.")
                    request.session['pending_verification_user_id'] = updated_user.id
                    return redirect('login')

            # ✅ Final save (this runs ProviderProfileForm.save for providers)
            updated_user = form.save(commit=True)

            messages.success(request, 'Your profile has been updated successfully.')

            # ✅ Role-based redirect
            if request.user.role == USER_ROLE.User:
                return redirect('user-profile')
            elif request.user.role == USER_ROLE.Admin:
                return redirect('admin-profile')
            elif request.user.role == USER_ROLE.Provider:
                return redirect('provider-profile')

    else:
        form = form_class(instance=request.user)

    return render(request, 'accounts/common/profile/profile.html', {
        'form': form,
        'is_provider': is_provider,
    })


@login_required
@admin_role_required(redirect_url='index')
def admin_user_management_view(request):
    query = request.GET.get('q', '')
    status = request.GET.get('status', '')

    # All users
    user_list = (
    User.objects
    .filter(role=USER_ROLE.User)
    .order_by('-updated_at')
    )

    if query:
        user_list = user_list.filter(name__icontains=query)

    if status in ['0', '1']:
        user_list = user_list.filter(is_active=(status == '0'))

    paginator = Paginator(user_list, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    get_params = request.GET.copy()
    if 'page' in get_params:
        get_params.pop('page')

    context = {
        'page_obj': page_obj,
        'query': query,
        'status': status,
        'get_params': get_params.urlencode()
    }
    return render(request, 'accounts/admin/users.html', context)

@login_required
@admin_role_required(redirect_url='index')
def admin_user_detail(request, pk):
    user = get_object_or_404(
        User,
        pk=pk,
        role__in=[USER_ROLE.User, USER_ROLE.Admin]
    )

    return render(request, 'accounts/admin/admin-user-detail.html', {"user": user})

# for user
@login_required
@user_role_required()
def user_home(request):
    user = request.user

    # Upcoming bookings = confirmed/pending and preferred_time in the future (5 most recent)
    upcoming_bookings = (
        Booking.objects.filter(
            user=request.user,
            status__in=[0, 1],
            preferred_time__gte=timezone.now(),
        )
        .select_related("service", "provider__user")
        .order_by("preferred_time")[:5]
    )

    # Recent completed bookings (5 most recent)
    recent_bookings = (
        Booking.objects.filter(
            user=user,
            status=2,  # Completed
        )
        .select_related("service", "provider__user")
        .order_by("-preferred_time")[:5]
    )

    notifications = (
        Notification.objects.filter(user=user)
        .select_related("booking")
        .order_by("-created_at")[:10]  # get latest 10
    )

    Notification.objects.filter(user=user, is_read=False).update(is_read=True)

    return render(request, "accounts/user/index.html", {
        "upcoming_bookings": upcoming_bookings,
        "recent_bookings": recent_bookings,
        "notifications": notifications
    })

@login_required
@provider_role_required()
def provider_home(request):
    provider = ServiceProvider.objects.get(user=request.user)

    # Upcoming bookings for this provider (5 most recent)
    upcoming_bookings = (
        Booking.objects.filter(
            provider=provider,
            status__in=[0, 1],  # Pending or Confirmed
            preferred_time__gte=timezone.now(),
        )
        .select_related("service", "user")
        .order_by("preferred_time")[:5]
    )

    # Recent completed bookings (5 most recent)
    recent_bookings = (
        Booking.objects.filter(
            provider=provider,
            status=2,  # Completed
        )
        .select_related("service", "user")
        .order_by("-preferred_time")[:5]
    )

    notifications = (
        Notification.objects.filter(user=request.user)
        .select_related("booking")
        .order_by("-created_at")[:10]  # get latest 10
    )

    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return render(request, "accounts/provider/index.html", {
            "upcoming_bookings": upcoming_bookings,
            "recent_bookings": recent_bookings,
            "notifications": notifications,
    })

from django.contrib.gis.geos import Point
# for provider
@with_transaction(fallback_url_name='provider-register')
def provider_register(request):
    if request.method == 'POST':
        user_form = ProviderRegisterForm(request.POST, request.FILES)
        provider_form = ServiceProviderForm(request.POST)
        if user_form.is_valid() and provider_form.is_valid():
            user = user_form.save(commit=False)
            if settings.NEED_VERIFICATION:

                # check email validity using reusable ZeroBounce validator (comment it because free is limited)
                validation = validate_email_with_zerobounce(user.email)
                if not validation["success"]:
                    messages.error(request, validation["message"])
                    return render(request, 'accounts/provider/register.html',{'user_form':user_form,'provider_form':provider_form})

                user.is_verified = False
            user.is_active = False
            user.role = USER_ROLE.Provider
            user.save()

            provider = ServiceProvider.objects.create(
                user=user,
                bio=provider_form.cleaned_data.get("bio", ""),
                service_area=provider_form.cleaned_data.get("service_area", ""),
                # verification_status defaults to 0
            )
            lat = float(request.POST.get("latitude"))
            lon = float(request.POST.get("longitude"))
            provider.location = Point(lon, lat, srid=4326)
            provider.save()

             # Reverse geocode to get service_area (city/township)
            geolocator = Nominatim(user_agent="local-service-finder")
            location = geolocator.reverse((lat, lon), language="en")

            if location and "address" in location.raw:
                address = location.raw["address"]
                # Example: get township or city or state
                provider.service_area = address.get("suburb") or address.get("city") or address.get("state")

            provider.save()
           # Save provider services
            selected_services = user_form.cleaned_data.get("services")
            for service in selected_services:
                ProviderService.objects.create(
                    provider=provider,
                    service=service,
                    price_per_hour=10000  # default price, need to consider this to include or not(AKSO)
                )
            if settings.NEED_VERIFICATION:
                send_verification_email(request, user)
                messages.success(request, "Provider account created. Please verify first and then wait to verify by admin.")
                return redirect('login')

            messages.success(request, "Provider account created. Please wait to verify by admin.")
            return redirect('login')
    else:
        user_form = ProviderRegisterForm()
        provider_form = ServiceProviderForm()
    return render(request,'accounts/provider/register.html',{'user_form':user_form,'provider_form':provider_form})

@login_required
@admin_role_required(redirect_url='index')
def provider_requests(request):
    query = request.GET.get('q', '')
    status = request.GET.get('status', '')  # new filter param
    provider_list = User.objects.filter(role=USER_ROLE.Provider).select_related('serviceprovider').order_by('-updated_at')

    if query:
        provider_list = provider_list.filter(name__icontains=query)

    if status in ['0', '1', '2']:
        provider_list = provider_list.filter(serviceprovider__verification_status=int(status))

    paginator = Paginator(provider_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'query': query,
        'status': status,
        'get_params': restore_query_params(request),
    }
    return render(request, 'accounts/admin/provider_requests.html', context)


@login_required
@with_transaction(fallback_url_name='admin_provider_verify')
@admin_role_required(redirect_url='index')
def provider_verify(request, provider_id):
    if request.method == "POST":
        provider = get_object_or_404(ServiceProvider, id=provider_id)
        new_status = request.POST.get('verification_status')

        if new_status in ['0', '1', '2']:
            new_status = int(new_status)

            # if provider is currently approved and admin tries to change to pending/rejected
            if provider.verification_status == 1 and new_status in [0, 2]:
                # Check active bookings (pending/confirmed = 0,1)
                active_bookings = provider.bookings.filter(status__in=[0, 1])
                if active_bookings.exists():
                    messages.error(
                        request,
                        f"Cannot change status for {provider.user.name} because they have active bookings."
                    )
                    return redirect(request.META.get('HTTP_REFERER', 'provider-requests'))

            # Update provider status
            provider.verification_status = new_status

            # Sync user active status
            if new_status == 1:  # Approved
                provider.user.is_active = True
            else:  # Pending or Rejected
                provider.user.is_active = False

            provider.user.save()
            provider.save()

            messages.success(
                request, f"Provider: {provider.user.name} status updated successfully."
            )

    return redirect(request.META.get('HTTP_REFERER', 'provider-requests'))


@login_required
@admin_role_required(redirect_url='index')
def provider_requests_view(request, provider_id):
    provider = (
        User.objects
        .filter(id=provider_id, role=USER_ROLE.Provider)
        .select_related('serviceprovider')  # avoids N+1
        .prefetch_related(
            'serviceprovider__services__service'  # fetch related ProviderService and Service
        )
        .first()
    )

    return render(request, 'accounts/provider/detail.html', {'provider': provider})

from django.utils.dateparse import parse_date

@login_required
@role_required([USER_ROLE.Admin, USER_ROLE.User])
def user_reiew_list(request):
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')

    # Base queryset
    if request.user.role == USER_ROLE.User:
        reviews = Review.objects.filter(reviewer_type='user', user=request.user)
    else:
        reviews = Review.objects.all()

    # Filter by booking date if provided
    if date_from:
        reviews = reviews.filter(booking__preferred_time__date__gte=parse_date(date_from))
    if date_to:
        reviews = reviews.filter(booking__preferred_time__date__lte=parse_date(date_to))

    # Optimizations
    reviews = reviews.select_related('user', 'provider__user', 'booking') \
                     .prefetch_related('provider__services') \
                     .order_by('-updated_at')

    # Pagination
    paginator = Paginator(reviews, 5)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    get_params = request.GET.copy()
    if 'page' in get_params:
        get_params.pop('page')

    return render(request,'accounts/review/user_review_list.html', {"page_obj": page_obj, 'get_params': get_params.urlencode()})

@login_required
@user_role_required(redirect_url='index')
@with_transaction(fallback_url_name='user-review-create')
def create_user_review(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)

    if Review.objects.filter(booking=booking).exists():
        messages.error(request, "You have already submitted a review for this booking.")
        return redirect('user-review-list')

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)

            # Fill in the missing fields
            review.booking = booking
            review.user = request.user     # reviewer is the logged-in user
            review.provider = booking.provider
            review.reviewer_type = 'user'  # since a normal user is reviewing provider
            review.save()
            messages.success(
                request, f"Your review for {booking.provider.user.name} has been submitted successfully."
            )
            return redirect('user-review-list')
    else:
        form = ReviewForm()

    return render(
        request,
        'accounts/review/create_user_review.html',
        {'form': form,'booking':booking}
    )

@login_required
@user_role_required(redirect_url='index')
@with_transaction(fallback_url_name='user-review-edit')
def edit_user_review(request, pk):
    review = get_object_or_404(Review, id=pk, user=request.user)

    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, "Your review has been updated successfully.")
            return redirect('user-review-list')
    else:
        form = ReviewForm(instance=review)

    return render(request, 'accounts/review/edit_user_review.html', {'form': form, 'review': review})

@login_required
@user_role_required(redirect_url='index')
def delete_user_review(request, pk):
    review = get_object_or_404(Review,pk=pk)
    review.delete()
    messages.success(request, f'Your Review has been deleted.')
    return redirect('user-review-list')
