from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from services.models import Booking
from services.booking_notifications import notify_near, notify_expired

class Command(BaseCommand):
    help = "Send notifications for upcoming and expired bookings based on preferred_time in Yangon local time"

    def handle(self, *args, **kwargs):
        # Current time in Yangon local timezone
        now_local = timezone.localtime(timezone.now())

        # Upcoming bookings: within next 30 minutes Yangon time
        upcoming_start = now_local
        upcoming_end = now_local + timedelta(minutes=30)

        upcoming_bookings = Booking.objects.filter(
            status=1,  # Confirmed
            preferred_time__gte=upcoming_start,
            preferred_time__lte=upcoming_end
        )
        for booking in upcoming_bookings:
            notify_near(booking)

        # Expired bookings: preferred_time in the past (Yangon time)
        expired_bookings = Booking.objects.filter(
            status=1,
            preferred_time__lt=now_local
        )
        for booking in expired_bookings:
            notify_expired(booking)
