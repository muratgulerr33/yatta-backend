from django.urls import re_path
from . import consumers
from . import consumers_inbox

websocket_urlpatterns = [
    # Inbox route (kullanıcı bazlı) - önce eklenmeli (daha genel pattern)
    re_path(r"ws/chat/inbox/$", consumers_inbox.InboxConsumer.as_asgi()),
    # Conversation route (conversation bazlı)
    re_path(r"ws/chat/(?P<conversation_id>\d+)/$", consumers.ChatConsumer.as_asgi()),
]
