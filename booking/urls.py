from django.urls import path
from . import views

urlpatterns = [
    path('bookings/', views.booking_view, name='booking'),
    path('booking/create/<int:provider_id>/', views.booking_create_view, name='booking-create'),
    path("bookings/<int:pk>/", views.booking_detail, name="booking-detail"),
    path("bookings/<int:booking_id>/edit/", views.booking_edit, name="booking-edit"),
    path('booking/<int:booking_id>/cancel/', views.booking_cancel, name='booking-cancel'),
    path('user/history/', views.user_booking_history, name='history'),

    path('povider/booking/' , views.provider_booking_view, name='provider-booking'),
    path('provider/booking/update-status/<int:booking_id>/', views.provider_booking_update_status, name='provider-booking-update-status'),
    path("provider/booking/<int:booking_id>/active/", views.active_service, name="active-service"),
    path('provider/history/', views.provider_booking_history, name='provider-history'),

    path("account/admin/bookings/", views.admin_booking_view, name="admin-booking"),
    path("account/admin/bookings/<int:pk>/", views.admin_booking_detail, name="admin-booking-detail")
]
