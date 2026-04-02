from django.db import models
from local_service_finder.base_model import BaseModel
from accounts.models import User

class ChatRoom(BaseModel):
    participants = models.ManyToManyField(User, related_name='chat_rooms')
    
    def last_message_time(self):
        last_msg = self.messages.order_by('-created_at').first()
        if last_msg:
            return last_msg.created_at
        return self.updated_at

    def __str__(self):
        return f"ChatRoom id-({self.id})"
    
class Chat(BaseModel):
    conversation = models.ForeignKey(
        ChatRoom, on_delete=models.CASCADE, related_name='messages'
    )
    sender = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='sent_messages'
    )
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return self.sender.name