from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import ChatRoom, Chat
from accounts.models import User
from django.db.models import Max, F
from django.db.models.functions import Coalesce
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

@login_required
def chat_rooms_list(request):
    chat_rooms = request.user.chat_rooms.annotate(
        last_message_time=Coalesce(Max('messages__created_at'), F('updated_at'))
    ).order_by('-last_message_time')
    
    rooms_data = []
    
    for room in chat_rooms:
        # Find the other participant
        other_user = room.participants.exclude(id=request.user.id).first()
        last_msg = room.messages.order_by('-created_at').first()
        unread_count = room.messages.filter(is_read=False).exclude(sender=request.user).count()
        
        rooms_data.append({
            'room_id': room.id,
            'participant_name': other_user.name if other_user else "Unknown",
            'participant_email': other_user.email if other_user else "",
            'participant_profile': other_user.profile_image.url if other_user and other_user.profile_image else None,
            'last_message': last_msg.content if last_msg else None,
            'last_message_time': last_msg.created_at.isoformat() if last_msg else None,
            "unread_count": unread_count
        })

    return JsonResponse({'chat_rooms': rooms_data})

@login_required
def start_chat_with_provider(request, provider_id):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request"}, status=400)
    
    provider = User.objects.get(id=provider_id)

    # Check if chatroom already exists
    room = ChatRoom.objects.filter(participants=request.user).filter(participants=provider).first()
                           
    if not room:
        room = ChatRoom.objects.create()
        room.participants.add(request.user, provider)
    
    # notify_new_room(provider_id, room)

    return JsonResponse({"room_id": room.id})

@login_required
def get_messages(request, room_id):
    room = ChatRoom.objects.get(id=room_id, participants=request.user)
    messages = room.messages.select_related("sender").all()

    data = [
        {
            "id": msg.id,
            "sender": msg.sender.name,
            "sender_id": msg.sender.id,
            "content": msg.content,
            "is_own": msg.sender.id == request.user.id,
            "created_at": msg.created_at.strftime("%Y-%m-%d %H:%M"),
        }
        for msg in messages
    ]
    return JsonResponse({"messages": data})

@login_required
def send_message(request, room_id):
    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        if not content:
            return JsonResponse({"error": "Message cannot be empty"}, status=400)

        try:
            room = ChatRoom.objects.get(id=room_id, participants=request.user)
        except ChatRoom.DoesNotExist:
            return JsonResponse({"error": "Room not found"}, status=404)

        msg = Chat.objects.create(
            conversation=room,
            sender=request.user,
            content=content,
        )

        return JsonResponse({
            "id": msg.id,
            "sender": msg.sender.name,
            "sender_id": msg.sender.id,
            "is_own": msg.sender.id == request.user.id,
            "content": msg.content,
            "created_at": msg.created_at.strftime("%Y-%m-%d %H:%M"),
        })
        
def notify_new_room(user_id, room):
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"user_{user_id}",
        {
        "type": "new.room",
        "room": {
            "id": room.id
        },
    }
    )
    
@login_required
def mark_read(request, room_id):
    user = request.user
    Chat.objects.filter(conversation_id=room_id, is_read=False).exclude(sender=user).update(is_read=True)
    return JsonResponse({"status": "ok"})