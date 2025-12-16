from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from django.conf import settings
from chat.models import Conversation
from .serializers import LivekitTokenRequestSerializer, LivekitTokenResponseSerializer
import os
import uuid
from datetime import datetime, timedelta

User = get_user_model()

# LiveKit SDK import (eğer yüklü değilse hata verecek)
try:
    import livekit.api as api
except ImportError:
    api = None


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_livekit_token(request):
    """
    LiveKit Access Token üretir.
    
    Request:
    {
        "conversation_id": 123,
        "call_type": "audio" | "video",
        "call_id": "optional-call-session-id"
    }
    
    Response:
    {
        "livekit_url": "wss://...",
        "room": "yatta_conv_123_<callid>",
        "token": "<jwt>",
        "identity": "user_42",
        "call_type": "video"
    }
    """
    # #region agent log
    import json
    import os
    from datetime import datetime
    DEBUG_LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.cursor', 'debug.log')
    try:
        log_entry = {
            "id": f"log_{int(datetime.now().timestamp() * 1000)}",
            "timestamp": int(datetime.now().timestamp() * 1000),
            "location": "rtc/views.py:get_livekit_token:entry",
            "message": "get_livekit_token called",
            "data": {
                "user": str(request.user) if hasattr(request, 'user') else None,
                "user_authenticated": request.user.is_authenticated if hasattr(request, 'user') and request.user else False,
                "user_id": request.user.id if hasattr(request, 'user') and request.user and hasattr(request.user, 'id') else None,
                "request_data": request.data if hasattr(request, 'data') else None,
            },
            "sessionId": "debug-session",
            "runId": "post-fix",
            "hypothesisId": "E"
        }
        with open(DEBUG_LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
    except Exception:
        pass
    # #endregion
    
    # Serializer ile request doğrula
    serializer = LivekitTokenRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
    
    conversation_id = serializer.validated_data['conversation_id']
    call_type = serializer.validated_data['call_type']
    call_id = serializer.validated_data.get('call_id') or str(uuid.uuid4())[:8]
    
    # 1) Conversation membership kontrolü (security)
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        is_participant = conversation.participants.filter(id=request.user.id).exists()
        
        if not is_participant:
            return Response(
                {'error': 'Bu conversation\'ın katılımcısı değilsiniz'},
                status=status.HTTP_403_FORBIDDEN
            )
    except Conversation.DoesNotExist:
        return Response(
            {'error': 'Conversation bulunamadı'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # 2) LiveKit SDK kontrolü
    if api is None:
        return Response(
            {'error': 'LiveKit SDK yüklü değil'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    
    # 3) Env değişkenlerini al (settings.py'den, default değerler orada)
    livekit_url = getattr(settings, 'LIVEKIT_URL', None)
    livekit_api_key = getattr(settings, 'LIVEKIT_API_KEY', None)
    livekit_api_secret = getattr(settings, 'LIVEKIT_API_SECRET', None)
    
    # #region agent log
    try:
        log_entry = {
            "id": f"log_{int(datetime.now().timestamp() * 1000)}",
            "timestamp": int(datetime.now().timestamp() * 1000),
            "location": "rtc/views.py:get_livekit_token:env_check",
            "message": "LiveKit env variables check",
            "data": {
                "livekit_url_exists": livekit_url is not None,
                "livekit_api_key_exists": livekit_api_key is not None,
                "livekit_api_secret_exists": livekit_api_secret is not None,
                "all_present": all([livekit_url, livekit_api_key, livekit_api_secret]),
            },
            "sessionId": "debug-session",
            "runId": "post-fix",
            "hypothesisId": "F"
        }
        with open(DEBUG_LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
    except Exception:
        pass
    # #endregion
    
    if not all([livekit_url, livekit_api_key, livekit_api_secret]):
        return Response(
            {'error': 'LiveKit yapılandırması eksik (LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET)'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    
    # 4) Room name oluştur
    room_name = f"yatta_conv_{conversation_id}_{call_id}"
    
    # 5) Identity oluştur (deterministic: user_<id>)
    identity = f"user_{request.user.id}"
    
    # 6) Token oluştur
    # LiveKit Python SDK kullanarak token üret
    # TTL: 10 dakika (600 saniye)
    token_ttl = timedelta(minutes=10)
    
    try:
        # LiveKit VideoGrants oluştur
        grants = api.VideoGrants(
            room_join=True,
            room=room_name,
            can_publish=True,
            can_subscribe=True,
            can_publish_data=True,
        )
        
        # LiveKit AccessToken oluştur
        token_obj = api.AccessToken(livekit_api_key, livekit_api_secret) \
            .with_identity(identity) \
            .with_grants(grants)
        
        # TTL ve name ekle (eğer destekleniyorsa)
        try:
            token_obj = token_obj.with_ttl(token_ttl)
        except AttributeError:
            # TTL desteklenmiyorsa devam et
            pass
        
        try:
            user_name = getattr(request.user, 'email', request.user.username) or f"User {request.user.id}"
            token_obj = token_obj.with_name(user_name)
        except AttributeError:
            # with_name desteklenmiyorsa devam et
            pass
        
        # JWT token'a çevir
        token = token_obj.to_jwt()
        
        # 7) Response oluştur
        response_data = {
            'livekit_url': livekit_url,
            'room': room_name,
            'token': token,
            'identity': identity,
            'call_type': call_type,
        }
        
        response_serializer = LivekitTokenResponseSerializer(data=response_data)
        if response_serializer.is_valid():
            return Response(response_serializer.validated_data, status=status.HTTP_200_OK)
        else:
            return Response(
                {'error': 'Response serialization hatası', 'details': response_serializer.errors},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            
    except Exception as e:
        return Response(
            {'error': f'Token oluşturma hatası: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )





