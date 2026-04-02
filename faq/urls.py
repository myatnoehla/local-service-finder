from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="faq-index"),
    path("admin_faq",views.admin_faq_list,name="admin-faq-list"),
    path('admin_faq_add',views.admin_faq_add,name="admin-faq-add"),
    path('admin_faq_edit/<int:pk>',views.admin_faq_edit,name="admin-faq-edit"),
    path('admin_faq_detail/<int:pk>',views.admin_faq_detail,name="admin-faq-detail"),
    path('admin_faq_delete/<int:pk>',views.admin_faq_delete,name="admin-faq-delete")
]
