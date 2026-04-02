from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .views import CustomPasswordResetView, CustomPasswordResetConfirmView, resend_password_reset_email,CustomPasswordResetDoneView
urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('verify/<uidb64>/<token>/', views.verify_email, name='verify_email'),
    path('resend-verification/', views.resend_verification_view, name='resend_verification'),
    path('logout/', views.logout_view, name='logout'),

    # for forgot-password
    path('password-reset/', CustomPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/',CustomPasswordResetDoneView.as_view(),name='password_reset_done'),
    path('reset/<uidb64>/<token>/', CustomPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password-reset/resend/', resend_password_reset_email, name='password_reset_resend'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(template_name='accounts/forgot-password/password_reset_complete.html'), name='password_reset_complete'),

    # admin-panel
    path('admin/home/', views.admin_home, name='admin-home'),
    path('admin/profile/', views.profile_view, name='admin-profile'),
    path('admin/provider-requests/', views.provider_requests, name='provider-requests'),
    path('admin/provider-requests/<int:provider_id>/', views.provider_requests_view, name='admin-provider-detail'),
    path('admin/provider-verify/<int:provider_id>/', views.provider_verify, name='admin_provider_verify'),
    path('admin/users', views.admin_user_management_view , name='admin-user-management'),
    path("admin/users/<int:pk>/", views.admin_user_detail, name="admin-user-detail"),

    # user
    path('user/home/', views.user_home, name='user-home'),
    path('user/profile/', views.profile_view, name='user-profile'),

    # provider
    path('provider/register/', views.provider_register, name='provider-register'),
    path('provider/home/', views.provider_home, name='provider-home'),
    path('provider/profile/', views.profile_view, name='provider-profile'),

    #review
    path('user/review/',views.user_reiew_list,name="user-review-list"),
    path('user/review/create/<int:booking_id>/', views.create_user_review, name='user-review-create'),
    path('user/review/edit/<int:pk>',views.edit_user_review, name="user-review-edit"),
    path('user/review/delete/<int:pk>/', views.delete_user_review, name='user-review-delete'),

]
