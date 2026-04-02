from django.urls import path
from . import views
urlpatterns = [
    path('account/admin/services/', views.admin_services_view, name='admin-services'),
    path('account/admin/services/add/', views.admin_add_service, name='admin-add-service'),
    path('account/admin/services/<int:pk>/edit/', views.admin_edit_service, name='admin-edit-service'),
    path('account/admin/services/<int:pk>/', views.admin_service_detail, name='admin-service-detail'),
    path('accont/admin/services/<int:pk>/toggle-featured/', views.toggle_featured, name='toggle-featured'),
    path('account/services/delete/<int:service_id>/', views.admin_delete_service, name='admin_delete_service'),
    path("account/users/<int:pk>/toggle-status/", views.toggle_user_status, name="toggle-user-status"),

    path('account/provider/services/', views.provider_services, name='provider-services'),
    path('account/provider/services/<int:pk>/edit/', views.edit_provider_service, name='edit-provider-service'),
    path('account/provider/services/<int:pk>/delete/', views.delete_provider_service, name='delete-provider-service'),

    path('services/',views.service_list, name='service-list'),
    path('services/<int:pk>/',views.service_detail, name='service-detail'),

    path('providers/',views.provider_list, name='provider-list'),
    path('providers/<int:pk>/',views.provider_detail, name='provider-detail'),

    path('schedule', views.schedul_task, name='schedule'),
]
