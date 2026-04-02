from django.contrib import admin
from .models import (
    Booking,
    ProviderService,
    ProviderTimeSlot,
    Review,
    Service,
    ServiceProvider,
    Notification,
)

admin.site.register(Booking)
admin.site.register(ProviderService)
admin.site.register(ProviderTimeSlot)
admin.site.register(Review)
admin.site.register(Service)
admin.site.register(ServiceProvider)
admin.site.register(Notification)
