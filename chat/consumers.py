import json
import uuid
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from core.permissions import _user_role_slug
from .models import Conversation, Message
from rtc.models import CallSession

User = get_user_model()



class ChatConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
        self.room_group_name = f"chat_{self.conversation_id}"
        
        print(f"[WS CONNECT] Conversation ID: {self.conversation_id}")
        
        # Middleware'den gelen user'ı al
        user = self.scope.get("user", AnonymousUser())
        is_authenticated = getattr(user, 'is_authenticated', False)
        
        print(f"[WS CONNECT] User: {user} (authenticated: {is_authenticated})")
        
        # 1) Auth kontrolü
        if not user.is_authenticated:
            print("[WS CONNECT] User not authenticated, closing with code 4001")
            await self.close(code=4001)
            return
        
        # User'ı instance variable'a kaydet (is_participant ve is_member için gerekli)
        self.user = user
        
        # 2) Conversation participant kontrolü (security)
        is_participant = await self.is_participant()
        print(f"[WS CONNECT] Is participant: {is_participant}")
        
        if not is_participant:
            print("[WS CONNECT] User is not participant, closing with code 4003")
            await self.close(code=4003)
            return
        
        # 3) Member rolü kontrolü (gerekliyse)
        is_member = await self.is_member()
        print(f"[WS CONNECT] Is member: {is_member}")
        
        if not is_member:
            print("[WS CONNECT] User is not member, closing with code 4003")
            await self.close(code=4003)
            return
        
        # Gruba katıl
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()
        
        print(f"[WS CONNECT] Connection accepted for user {user.id}")

    async def disconnect(self, close_code):
        # Grubtan çık
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive_json(self, content):
        message_type = content.get("type")
        
        if message_type == "message":
            text = content.get("text", "").strip()
            if text:
                # DB'ye mesaj kaydet
                message = await self.save_message(text)
                
                # Gruba yayınla
                # conversation_id string olarak geliyor, int'e çevir
                conversation_id_int = int(self.conversation_id) if isinstance(self.conversation_id, str) else self.conversation_id
                
                # 1. Conversation grubuna mesaj gönder (mevcut davranış)
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        "type": "chat_message",
                        "message": {
                            "id": message.id,
                            "conversation": conversation_id_int,  # Frontend'in filtrelemesi için gerekli (int olarak gönder)
                            "sender": {
                                "id": self.user.id,
                                "username": self.user.username,
                                "email": getattr(self.user, 'email', ''),  # Frontend interface'inde email de var
                            },
                            "text": message.text,
                            "created_at": message.created_at.isoformat(),
                            "read_at": None,  # Frontend interface'inde read_at de var
                        }
                    }
                )
                
                # 2. Conversation participants'larına inbox event gönder
                participant_ids = await self.get_conversation_participant_ids()
                
                # Her participant için inbox event gönder
                for participant_id in participant_ids:
                    # Kendi mesajını kendine gönderme (zaten conversation WS'den alıyor)
                    if participant_id != self.user.id:
                        await self.channel_layer.group_send(
                            f"user_{participant_id}",
                            {
                                "type": "inbox_event",
                                "event": "message_created",
                                "conversation_id": conversation_id_int,
                                "message_id": message.id,
                            }
                        )
        
        elif message_type == "call_invite":
            # Arama başlatma
            await self.handle_call_invite(content)
        
        elif message_type == "call_accept":
            # Arama kabul etme
            await self.handle_call_accept(content)
        
        elif message_type == "call_reject":
            # Arama reddetme
            await self.handle_call_reject(content)
        
        elif message_type == "call_end":
            # Arama bitirme
            await self.handle_call_end(content)
        
        elif message_type == "call_invite":
            await self.handle_call_invite(content)
        
        elif message_type == "call_accept":
            await self.handle_call_accept(content)
        
        elif message_type == "call_reject":
            await self.handle_call_reject(content)
        
        elif message_type == "call_end":
            await self.handle_call_end(content)

    async def chat_message(self, event):
        # Frontend'in beklediği format: {type: "message", message: {...}}
        await self.send_json({
            "type": "message",
            "message": event["message"]
        })

    @database_sync_to_async
    def is_member(self):
        """Kullanıcının member rolünde olup olmadığını kontrol et"""
        return _user_role_slug(self.user) == "member"

    @database_sync_to_async
    def is_participant(self):
        """Kullanıcının conversation'ın participant'ı olup olmadığını kontrol et"""
        try:
            conversation = Conversation.objects.get(id=self.conversation_id)
            is_participant = conversation.participants.filter(id=self.user.id).exists()
            return is_participant
        except Conversation.DoesNotExist:
            print(f"[WS CONNECT] Conversation {self.conversation_id} not found")
            return False
        except Exception as e:
            print(f"[WS CONNECT] Error checking participant: {e}")
            return False

    @database_sync_to_async
    def save_message(self, text):
        conversation = Conversation.objects.get(id=self.conversation_id)
        message = Message.objects.create(
            conversation=conversation,
            sender=self.user,
            text=text
        )
        # Conversation'ın updated_at'ini güncelle
        conversation.save()  # auto_now=True olduğu için otomatik güncellenir
        return message
    
    @database_sync_to_async
    def get_conversation_participant_ids(self):
        """Conversation'ın tüm participant ID'lerini döndür"""
        try:
            conversation = Conversation.objects.get(id=self.conversation_id)
            participant_ids = list(conversation.participants.values_list('id', flat=True))
            return participant_ids
        except Conversation.DoesNotExist:
            print(f"[WS] Conversation {self.conversation_id} not found for participant list")
            return []
        except Exception as e:
            print(f"[WS] Error getting participant IDs: {e}")
            return []
    
    async def handle_call_invite(self, content):
        """Arama başlatma handler'ı"""
        call_type = content.get("call_type", "video")  # video veya audio
        client_request_id = content.get("client_request_id")
        conversation_id_int = int(self.conversation_id) if isinstance(self.conversation_id, str) else self.conversation_id
        
        # 1) Membership doğrula (zaten connect'te yapıldı ama tekrar kontrol)
        is_participant = await self.is_participant()
        if not is_participant:
            await self.send_json({
                "type": "error",
                "message": "Bu conversation'ın katılımcısı değilsiniz"
            })
            return
        
        # 2) CallSession oluştur (ringing status)
        call_id = client_request_id or f"cs_{uuid.uuid4().hex[:8]}"
        call_session = await self.create_call_session(call_type, call_id)
        
        if not call_session:
            await self.send_json({
                "type": "error",
                "message": "Arama oturumu oluşturulamadı"
            })
            return
        
        # 3) Diğer katılımcılara inbox/user group üzerinden call_incoming yolla
        # Önce receiver'ın meşgul olup olmadığını kontrol et
        participant_ids = await self.get_conversation_participant_ids()
        
        for participant_id in participant_ids:
            if participant_id != self.user.id:
                # Receiver'ın aktif çağrısı var mı kontrol et
                is_busy = await self.is_user_busy(participant_id)
                
                if is_busy:
                    # Receiver meşgul, call_busy gönder
                    await self.channel_layer.group_send(
                        f"user_{participant_id}",
                        {
                            "type": "inbox_event",
                            "event": "call_busy",
                            "conversation_id": conversation_id_int,
                            "call_id": call_id,
                            "from_user": {
                                "id": self.user.id,
                                "email": getattr(self.user, 'email', ''),
                                "username": self.user.username,
                            }
                        }
                    )
                    # Initiator'a busy mesajı gönder
                    await self.send_json({
                        "type": "call_busy",
                        "conversation_id": conversation_id_int,
                        "call_id": call_id,
                        "message": "Kullanıcı şu anda meşgul",
                    })
                else:
                    # Normal call_incoming gönder
                    await self.channel_layer.group_send(
                        f"user_{participant_id}",
                        {
                            "type": "inbox_event",
                            "event": "call_incoming",
                            "conversation_id": conversation_id_int,
                            "call_id": call_id,
                            "call_type": call_type,
                            "from_user": {
                                "id": self.user.id,
                                "email": getattr(self.user, 'email', ''),
                                "username": self.user.username,
                            }
                        }
                    )
        
        # Initiator'a onay gönder
        await self.send_json({
            "type": "call_invite_sent",
            "call_id": call_id,
            "conversation_id": conversation_id_int,
            "call_type": call_type,
        })
    
    async def handle_call_accept(self, content):
        """Arama kabul etme handler'ı"""
        call_id = content.get("call_id")
        if not call_id:
            await self.send_json({
                "type": "error",
                "message": "call_id gerekli"
            })
            return
        
        conversation_id_int = int(self.conversation_id) if isinstance(self.conversation_id, str) else self.conversation_id
        
        # CallSession'ı bul ve active yap
        call_session = await self.accept_call_session(call_id)
        
        if not call_session:
            await self.send_json({
                "type": "error",
                "message": "Arama oturumu bulunamadı"
            })
            return
        
        # Room name oluştur
        room_name = f"yatta_conv_{conversation_id_int}_{call_id}"
        
        # Tüm katılımcılara call_accept publish
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "call_accept",
                "call_id": call_id,
                "conversation_id": conversation_id_int,
                "room": room_name,
                "accepted_by": {
                    "id": self.user.id,
                    "email": getattr(self.user, 'email', ''),
                    "username": self.user.username,
                }
            }
        )
    
    async def handle_call_reject(self, content):
        """Arama reddetme handler'ı"""
        call_id = content.get("call_id")
        if not call_id:
            await self.send_json({
                "type": "error",
                "message": "call_id gerekli"
            })
            return
        
        conversation_id_int = int(self.conversation_id) if isinstance(self.conversation_id, str) else self.conversation_id
        
        # CallSession'ı reject yap
        await self.reject_call_session(call_id)
        
        # Tüm katılımcılara call_reject publish
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "call_reject",
                "call_id": call_id,
                "conversation_id": conversation_id_int,
                "rejected_by": {
                    "id": self.user.id,
                    "email": getattr(self.user, 'email', ''),
                    "username": self.user.username,
                }
            }
        )
    
    async def handle_call_end(self, content):
        """Arama bitirme handler'ı"""
        call_id = content.get("call_id")
        if not call_id:
            await self.send_json({
                "type": "error",
                "message": "call_id gerekli"
            })
            return
        
        conversation_id_int = int(self.conversation_id) if isinstance(self.conversation_id, str) else self.conversation_id
        
        # CallSession'ı end yap
        await self.end_call_session(call_id)
        
        # Tüm katılımcılara call_end publish
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "call_end",
                "call_id": call_id,
                "conversation_id": conversation_id_int,
                "ended_by": {
                    "id": self.user.id,
                    "email": getattr(self.user, 'email', ''),
                    "username": self.user.username,
                }
            }
        )
    
    # Call event handler methods (WebSocket'e gönder)
    async def call_accept(self, event):
        await self.send_json({
            "type": "call_accept",
            "call_id": event["call_id"],
            "conversation_id": event["conversation_id"],
            "room": event["room"],
            "accepted_by": event["accepted_by"],
        })
    
    async def call_reject(self, event):
        await self.send_json({
            "type": "call_reject",
            "call_id": event["call_id"],
            "conversation_id": event["conversation_id"],
            "rejected_by": event["rejected_by"],
        })
    
    async def call_end(self, event):
        await self.send_json({
            "type": "call_end",
            "call_id": event["call_id"],
            "conversation_id": event["conversation_id"],
            "ended_by": event["ended_by"],
        })
    
    # Database helper methods
    @database_sync_to_async
    def create_call_session(self, call_type, call_id):
        """CallSession oluştur"""
        try:
            conversation_id_int = int(self.conversation_id) if isinstance(self.conversation_id, str) else self.conversation_id
            print(f"[WS] Creating call session: conversation_id={conversation_id_int}, call_type={call_type}, call_id={call_id}, user_id={self.user.id}")
            
            conversation = Conversation.objects.get(id=conversation_id_int)
            print(f"[WS] Conversation found: {conversation.id}")
            
            # Aynı conversation'da aktif çağrı var mı kontrol et
            active_call = CallSession.objects.filter(
                conversation=conversation,
                status__in=['ringing', 'active']
            ).first()
            
            if active_call:
                print(f"[WS] Active call already exists: {active_call.call_id}")
                return None  # Zaten aktif çağrı var
            
            # Initiator'ın başka bir aktif çağrısı var mı kontrol et
            initiator_busy = CallSession.objects.filter(
                created_by=self.user,
                status__in=['ringing', 'active']
            ).exists()
            
            if initiator_busy:
                print(f"[WS] Initiator {self.user.id} is already busy")
                return None  # Initiator zaten meşgul
            
            call_session = CallSession.objects.create(
                conversation=conversation,
                call_type=call_type,
                call_id=call_id,
                created_by=self.user,
                status='ringing'
            )
            print(f"[WS] Call session created successfully: {call_session.id}")
            return call_session
        except Conversation.DoesNotExist:
            print(f"[WS] ERROR: Conversation {self.conversation_id} not found")
            import traceback
            traceback.print_exc()
            return None
        except Exception as e:
            print(f"[WS] ERROR creating call session: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    @database_sync_to_async
    def accept_call_session(self, call_id):
        """CallSession'ı kabul et"""
        try:
            call_session = CallSession.objects.get(
                call_id=call_id,
                conversation_id=self.conversation_id,
                status='ringing'
            )
            call_session.accept_call(self.user)
            return call_session
        except CallSession.DoesNotExist:
            print(f"[WS] Call session {call_id} not found")
            return None
        except Exception as e:
            print(f"[WS] Error accepting call session: {e}")
            return None
    
    @database_sync_to_async
    def reject_call_session(self, call_id):
        """CallSession'ı reddet"""
        try:
            call_session = CallSession.objects.get(
                call_id=call_id,
                conversation_id=self.conversation_id,
                status='ringing'
            )
            call_session.reject_call()
        except CallSession.DoesNotExist:
            print(f"[WS] Call session {call_id} not found")
        except Exception as e:
            print(f"[WS] Error rejecting call session: {e}")
    
    @database_sync_to_async
    def end_call_session(self, call_id):
        """CallSession'ı bitir"""
        try:
            call_session = CallSession.objects.get(
                call_id=call_id,
                conversation_id=self.conversation_id,
                status__in=['ringing', 'active']
            )
            call_session.end_call()
        except CallSession.DoesNotExist:
            print(f"[WS] Call session {call_id} not found")
        except Exception as e:
            print(f"[WS] Error ending call session: {e}")
    
    @database_sync_to_async
    def is_user_busy(self, user_id):
        """Kullanıcının aktif çağrısı var mı kontrol et"""
        try:
            # Kullanıcının aktif (ringing veya active) çağrısı var mı?
            active_call = CallSession.objects.filter(
                created_by_id=user_id,
                status__in=['ringing', 'active']
            ).exists()
            
            # Veya kullanıcı başka bir çağrıyı kabul etmiş mi?
            accepted_call = CallSession.objects.filter(
                accepted_by_id=user_id,
                status='active'
            ).exists()
            
            return active_call or accepted_call
        except Exception as e:
            print(f"[WS] Error checking user busy status: {e}")
            return False
