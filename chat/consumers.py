# consumers.py
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope["url_route"]["kwargs"].get("room_id", None)
        self.user = self.scope["user"]

        # Check if user is logged in
        if not self.scope["user"].is_authenticated:
            await self.close()
            return
        
        # Join the Personal Group
        self.user_group_name = f"user_{self.user.id}"
        await self.channel_layer.group_add(self.user_group_name, self.channel_name)

        # Join the chat room
        if self.room_id:
            self.room_group_name = f"chat_{self.room_id}"
            await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.user_group_name, self.channel_name)
        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        message = data.get("message", "").strip()
        user = self.scope["user"]

        if not message:
            return

        # Save message in DB
        msg = await self.save_message(user, self.room_id, message)

        # Broadcast to group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "id": msg["id"],
                "sender": msg["sender"],
                "sender_id": msg["sender_id"],
                "content": msg["content"],
                "created_at": msg["created_at"],
            }
        )
        
        # Send notifications to other participants
        participants = await self.get_participants(self.room_id)
        for participant in participants:
            if participant.id != self.user.id:
                await self.channel_layer.group_send(
                    f"user_{participant.id}",
                    {
                        "type": "chat_notification",
                        "room_id": self.room_id,
                        "last_message": msg["content"],
                        "sender_id": self.user.id,
                        "created_at": msg["created_at"],
                    },
                )

    async def chat_message(self, event):
        """Send message to WebSocket"""
        await self.send(text_data=json.dumps(event))
        
    async def chat_notification(self, event):
        await self.send(text_data=json.dumps(event))

    @database_sync_to_async
    def save_message(self, user, room_id, content):
        # Import here to prevent improper configured error
        from .models import ChatRoom, Chat 
        
        try:
            room = ChatRoom.objects.get(id=room_id, participants=user)
        except ChatRoom.DoesNotExist:
            return None

        msg = Chat.objects.create(
            conversation=room,
            sender=user,
            content=content,
        )
        return {
            "id": msg.id,
            "sender": msg.sender.name,
            "sender_id": msg.sender.id,
            "content": msg.content,
            "created_at": msg.created_at.strftime("%Y-%m-%d %H:%M"),
        }
        
    @database_sync_to_async
    def get_participants(self, room_id):
        from .models import ChatRoom
        return list(ChatRoom.objects.get(id=room_id).participants.all())
