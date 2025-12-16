from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsMember
from django.db.models import Q, Max
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer


class ConversationViewSet(viewsets.ModelViewSet):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated, IsMember]

    def get_queryset(self):
        # Sadece current user'ın participant olduğu conversation'lar
        # 0 mesajlı conversation'lar da dahil (messages__isnull=False filtresi YOK)
        user = self.request.user
        qs = (
            Conversation.objects.filter(participants=user)
            .annotate(last_message_at=Max("messages__created_at"))
            .order_by("-last_message_at", "-created_at")
            .prefetch_related('participants', 'messages')
            .distinct()
        )
        return qs

    @action(detail=False, methods=['post'], url_path="start-or-get")
    def start_or_get(self, request):
        """Yeni conversation başlat veya mevcut olanı döndür"""
        target_user_id = request.data.get('target_user_id')
        if not target_user_id:
            return Response(
                {'error': 'target_user_id gerekli'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Güvenlik: target_user_id'yi User instance'a çevir ve kontrol et
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        try:
            # String ID'yi int'e çevir (eğer string ise)
            target_user_id_int = int(target_user_id)
            target_user = User.objects.get(id=target_user_id_int, is_active=True)
        except (ValueError, TypeError):
            return Response(
                {'error': 'Geçersiz kullanıcı ID formatı'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except User.DoesNotExist:
            return Response(
                {'error': 'Hedef kullanıcı bulunamadı veya aktif değil'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Kendi kendine mesaj göndermeyi engelle
        if request.user.id == target_user.id:
            return Response(
                {'error': 'Kendi kendinize mesaj gönderemezsiniz'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Mevcut conversation var mı kontrol et
        conversation = Conversation.objects.filter(
            participants=request.user
        ).filter(
            participants=target_user
        ).distinct().first()

        if not conversation:
            # Yeni conversation oluştur
            conversation = Conversation.objects.create()
            # Her iki kullanıcıyı da ekle (User instance kullanarak güvenli)
            conversation.participants.add(request.user, target_user)
            # Explicit save (ManyToMany için gerekli değil ama emin olmak için)
            conversation.save()
            print(f"[API] Created conversation {conversation.id} with participants: {request.user.id}, {target_user.id}")

        # Participant'ların doğru eklendiğini kontrol et
        participant_ids = list(conversation.participants.values_list('id', flat=True))
        print(f"[API] Conversation {conversation.id} participants: {participant_ids}")

        serializer = self.get_serializer(conversation)
        return Response(serializer.data)


class MessageViewSet(viewsets.ModelViewSet):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated, IsMember]
    pagination_class = None  # Mesajlar için pagination kapatıldı - tüm mesajlar dönecek

    def get_queryset(self):
        # User'ın dahil olduğu conversation'ların mesajları
        conversation_id = self.request.query_params.get('conversation', None)
        if conversation_id:
            # Conversation'ın participant'ı mı kontrol et
            conversation = Conversation.objects.filter(
                id=conversation_id,
                participants=self.request.user
            ).first()
            if conversation:
                return Message.objects.filter(conversation=conversation)
        return Message.objects.none()

    def perform_create(self, serializer):
        # Sender = current user
        message = serializer.save(sender=self.request.user)
        
        # #region agent log
        import json
        import os
        from datetime import datetime
        DEBUG_LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.cursor', 'debug.log')
        try:
            log_entry = {
                "id": f"log_{int(datetime.now().timestamp() * 1000)}",
                "timestamp": int(datetime.now().timestamp() * 1000),
                "location": "views_api.py:perform_create",
                "message": "Message created via REST API",
                "data": {
                    "message_id": message.id,
                    "conversation_id": message.conversation.id,
                    "sender_id": message.sender.id,
                },
                "sessionId": "debug-session",
                "runId": "run1",
                "hypothesisId": "A"
            }
            with open(DEBUG_LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
        except Exception:
            pass
        # #endregion
        
        # REST API ile mesaj gönderildiğinde de inbox event publish et
        # (WebSocket üzerinden gönderildiğinde ChatConsumer.receive_json zaten yapıyor)
        conversation = message.conversation
        conversation_id = conversation.id
        
        # #region agent log
        try:
            participant_ids = list(conversation.participants.values_list('id', flat=True))
            log_entry = {
                "id": f"log_{int(datetime.now().timestamp() * 1000)}",
                "timestamp": int(datetime.now().timestamp() * 1000),
                "location": "views_api.py:perform_create",
                "message": "Getting conversation participants for inbox event",
                "data": {
                    "conversation_id": conversation_id,
                    "participant_ids": participant_ids,
                    "sender_id": message.sender.id,
                },
                "sessionId": "debug-session",
                "runId": "run1",
                "hypothesisId": "B"
            }
            with open(DEBUG_LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
        except Exception:
            pass
        # #endregion
        
        # Channel layer'a inbox event gönder
        channel_layer = get_channel_layer()
        if channel_layer:
            # Conversation grubuna mesaj gönder (WebSocket'te açık olanlar için)
            async_to_sync(channel_layer.group_send)(
                f"chat_{conversation_id}",
                {
                    "type": "chat_message",
                    "message": {
                        "id": message.id,
                        "conversation": conversation_id,
                        "sender": {
                            "id": message.sender.id,
                            "username": message.sender.username,
                            "email": getattr(message.sender, 'email', ''),
                        },
                        "text": message.text,
                        "created_at": message.created_at.isoformat(),
                        "read_at": None,
                    }
                }
            )
            
            # Her participant için inbox event gönder
            participant_ids = list(conversation.participants.values_list('id', flat=True))
            for participant_id in participant_ids:
                # Kendi mesajını kendine gönderme
                if participant_id != message.sender.id:
                    # #region agent log
                    try:
                        log_entry = {
                            "id": f"log_{int(datetime.now().timestamp() * 1000)}",
                            "timestamp": int(datetime.now().timestamp() * 1000),
                            "location": "views_api.py:perform_create",
                            "message": "Publishing inbox event to participant",
                            "data": {
                                "conversation_id": conversation_id,
                                "message_id": message.id,
                                "participant_id": participant_id,
                                "sender_id": message.sender.id,
                            },
                            "sessionId": "debug-session",
                            "runId": "run1",
                            "hypothesisId": "C"
                        }
                        with open(DEBUG_LOG_PATH, 'a', encoding='utf-8') as f:
                            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
                    except Exception:
                        pass
                    # #endregion
                    
                    async_to_sync(channel_layer.group_send)(
                        f"user_{participant_id}",
                        {
                            "type": "inbox_event",
                            "event": "message_created",
                            "conversation_id": conversation_id,
                            "message_id": message.id,
                        }
                    )
