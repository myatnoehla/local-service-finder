from django.urls import path
from . import views

urlpatterns = [
    path('rooms/', views.chat_rooms_list, name='chat_rooms_list'),
    path('room/<int:room_id>/mark-read/', views.mark_read, name='mark_read'),
    path("start/<int:provider_id>/", views.start_chat_with_provider, name="start_chat_with_provider"),
    path("room/<int:room_id>/messages/", views.get_messages, name="get_messages"),
    path("room/<int:room_id>/send/", views.send_message, name="send_message"),
]