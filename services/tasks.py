from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from services.models import Booking
from services.booking_notifications import notify_near, notify_expired
from django.db.models.signals import post_save, pre_save
from services.signals import booking_pre_save, booking_post_save

@shared_task
def send_booking_notifications():
    now_local = timezone.localtime(timezone.now())

    # Upcoming bookings
    upcoming_start = now_local
    upcoming_end = now_local + timedelta(minutes=30)
    upcoming_bookings = Booking.objects.filter(
        status=1,
        preferred_time__gte=upcoming_start,
        preferred_time__lte=upcoming_end,
        notified_near=False
    )
    for booking in upcoming_bookings:
        notify_near(booking)
        Booking.objects.filter(id=booking.id).update(notified_near=True)

    # Expired bookings
    expired_bookings = Booking.objects.filter(
        status=1,
        preferred_time__lt=now_local,
        notified_expired=False
    )   

    pre_save.disconnect(booking_pre_save, sender=Booking)
    post_save.disconnect(booking_post_save, sender=Booking)
    for booking in expired_bookings:
        notify_expired(booking)
        Booking.objects.filter(id=booking.id).update(notified_expired=True)

