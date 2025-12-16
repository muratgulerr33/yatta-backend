"""
Inbox WebSocket Consumer
Kullanıcı bazlı inbox event'leri için WebSocket consumer.
Her kullanıcı kendi inbox'u için bir WebSocket bağlantısı açar.
"""
import json
import os
from datetime import datetime
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.contrib.auth.models import AnonymousUser

# #region agent log
DEBUG_LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.cursor', 'debug.log')

def _write_debug_log(location: str, message: str, data: dict, hypothesis_id: str = None):
    """Write NDJSON log entry to debug.log"""
    try:
        log_entry = {
            "id": f"log_{int(datetime.now().timestamp() * 1000)}",
            "timestamp": int(datetime.now().timestamp() * 1000),
            "location": location,
            "message": message,
            "data": data,
            "sessionId": "debug-session",
            "runId": "run1",
        }
        if hypothesis_id:
            log_entry["hypothesisId"] = hypothesis_id
        
        with open(DEBUG_LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
    except Exception:
        pass  # Silent fail for logging
# #endregion


class InboxConsumer(AsyncJsonWebsocketConsumer):
    """
    Kullanıcı bazlı inbox WebSocket consumer.
    Her kullanıcı kendi user_{user_id} grubuna subscribe olur.
    """
    
    async def connect(self):
        # #region agent log
        _write_debug_log(
            "consumers_inbox.py:connect",
            "Inbox WS connect started",
            {},
            "A"
        )
        # #endregion
        
        # Middleware'den gelen user'ı al
        user = self.scope.get("user", AnonymousUser())
        is_authenticated = getattr(user, 'is_authenticated', False)
        user_id = getattr(user, 'id', None)
        username = getattr(user, 'username', None)
        
        # #region agent log
        _write_debug_log(
            "consumers_inbox.py:connect",
            "User from scope",
            {
                "user_id": user_id,
                "username": username,
                "is_authenticated": is_authenticated,
                "user_type": type(user).__name__
            },
            "A"
        )
        # #endregion
        
        print(f"[INBOX WS] Connect attempt for user: {user} (authenticated: {is_authenticated})")
        
        # Auth kontrolü
        if not user.is_authenticated:
            # #region agent log
            _write_debug_log(
                "consumers_inbox.py:connect",
                "Closing: user not authenticated",
                {"close_code": 4001},
                "A"
            )
            # #endregion
            print("[INBOX WS] User not authenticated, closing with code 4001")
            await self.close(code=4001)
            return
        
        # User'ı instance variable'a kaydet
        self.user = user
        self.user_group_name = f"user_{user.id}"
        
        # Kullanıcının inbox grubuna katıl
        await self.channel_layer.group_add(
            self.user_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # #region agent log
        _write_debug_log(
            "consumers_inbox.py:connect",
            "Inbox connection accepted",
            {"user_id": user.id, "group_name": self.user_group_name},
            "A"
        )
        # #endregion
        
        print(f"[INBOX WS] Connection accepted for user {user.id} (group: {self.user_group_name})")
    
    async def disconnect(self, close_code):
        # #region agent log
        user_id = getattr(getattr(self, 'user', None), 'id', None)
        group_name = getattr(self, 'user_group_name', None)
        _write_debug_log(
            "consumers_inbox.py:disconnect",
            "Inbox WS disconnect",
            {"user_id": user_id, "group_name": group_name, "close_code": close_code},
            "A"
        )
        # #endregion
        
        # Grubtan çık
        if hasattr(self, 'user_group_name'):
            await self.channel_layer.group_discard(
                self.user_group_name,
                self.channel_name
            )
            print(f"[INBOX WS] Disconnected from group: {self.user_group_name}")
    
    async def receive_json(self, content):
        """
        Client'tan mesaj almayacağız (şimdilik noop).
        İleride ping/pong veya başka komutlar eklenebilir.
        """
        # #region agent log
        _write_debug_log(
            "consumers_inbox.py:receive_json",
            "Inbox WS received message (noop)",
            {"content": content},
            "A"
        )
        # #endregion
        print(f"[INBOX WS] Received message (noop): {content}")
        # Şimdilik hiçbir şey yapmıyoruz
    
    async def inbox_event(self, event):
        """
        Inbox event'i frontend'e gönder.
        Event formatı:
        {
            "type": "inbox_event",
            "event": "message_created" | "call_incoming",
            "conversation_id": 12,
            "message_id": 123 (message_created için)
            veya
            "call_id": "cs_123", "call_type": "video", "from_user": {...} (call_incoming için)
        }
        """
        # #region agent log
        _write_debug_log(
            "consumers_inbox.py:inbox_event",
            "Sending inbox event to client",
            {"event": event},
            "A"
        )
        # #endregion
        
        event_type = event.get("event", "unknown")
        
        if event_type == "call_incoming":
            # Call incoming event için özel format
            await self.send_json({
                "type": "call_incoming",
                "conversation_id": event.get("conversation_id"),
                "call_id": event.get("call_id"),
                "call_type": event.get("call_type"),
                "from_user": event.get("from_user"),
            })
        elif event_type == "call_busy":
            # Call busy event için özel format
            await self.send_json({
                "type": "call_busy",
                "conversation_id": event.get("conversation_id"),
                "call_id": event.get("call_id"),
                "from_user": event.get("from_user"),
            })
        else:
            # Diğer event'ler için generic format (message_created vb.)
            await self.send_json({
                "type": "inbox_event",
                "event": event_type,
                "conversation_id": event.get("conversation_id"),
                "message_id": event.get("message_id"),
            })
        
        print(f"[INBOX WS] Sent inbox event: {event}")
