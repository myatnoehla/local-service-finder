from django.utils import timezone
from .models import Notification

def create_notification(user, booking, message):
    return Notification.objects.create(
        user=user,
        booking=booking,
        message=message,
    )

def notify_new_booking(booking):
    """Notify provider when a new booking is made"""
    booking_time = timezone.localtime(booking.preferred_time).strftime("%b. %d, %Y at %I:%M %p")
    message = f"New booking for '{booking.service.name}' by {booking.user.name} on {booking_time}."
    # Send notification to provider
    create_notification(booking.provider.user, booking, message)

def notify_confirmation(booking):
    """Notify user when booking is confirmed"""
    booking_time = timezone.localtime(booking.preferred_time).strftime("%b. %d, %Y at %I:%M %p")
    message = f"Your booking for '{booking.service.name}' with {booking.provider.user.name} on {booking_time} has been confirmed."
    create_notification(booking.user, booking, message)

def notify_cancellation(booking, canceled_by):
    booking_time = timezone.localtime(booking.preferred_time).strftime("%b. %d, %Y at %I:%M %p")
    service_name = booking.service.name

    if canceled_by == "user":
        message = f"{booking.user.name} canceled your booking for '{service_name}' on {booking_time}."
        create_notification(booking.provider.user, booking, message)
    elif canceled_by == "provider":
        message = f"{booking.provider.user.name} canceled your booking for '{service_name}' on {booking_time}."
        create_notification(booking.user, booking, message)

def notify_near(booking):
    """Notify both user and provider when booking is near"""
    # Use start_time if available, otherwise preferred_time
    dt = booking.preferred_time
    local_time = timezone.localtime(dt)
    booking_time = local_time.strftime("%b. %d, %Y at %I:%M %p")  # AM/PM format

    message = f"Reminder: Your booking for '{booking.service.name}' is coming up at {booking_time}."
    create_notification(booking.user, booking, message)
    create_notification(booking.provider.user, booking, message)

def notify_expired(booking):
    # Use start_time if available, otherwise preferred_time
    dt = booking.preferred_time
    local_time = timezone.localtime(dt)
    booking_time = local_time.strftime("%b. %d, %Y at %I:%M %p")  # AM/PM format

    message = (f"Your booking for '{booking.service.name}' scheduled at {booking_time} has expired.")
    create_notification(booking.user, booking, message)
    create_notification(booking.provider.user, booking, message)
