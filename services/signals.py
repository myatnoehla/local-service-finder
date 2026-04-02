from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from .models import Booking
from . import booking_notifications as notif

# ----------------------------
# Handle status change notifications
# ----------------------------
@receiver(pre_save, sender=Booking)
def booking_pre_save(sender, instance, **kwargs):
    if instance.pk:
        old = Booking.objects.get(pk=instance.pk)
        instance._old_status = old.status  # store old status temporarily

@receiver(post_save, sender=Booking)
def booking_post_save(sender, instance, created, **kwargs):
    if created:
        # New booking created
        if instance.status == 0:  # Pending
            notif.notify_new_booking(instance)  # notify provider
    else:
        old_status = getattr(instance, "_old_status", None)
        if old_status != instance.status:
            if instance.status == 1:
                notif.notify_confirmation(instance)
            elif instance.status == 3:
                notif.notify_cancellation(instance, "user")
            elif instance.status == 4:
                notif.notify_cancellation(instance, "provider")
