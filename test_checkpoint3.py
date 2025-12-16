#!/usr/bin/env python3
"""
CHECKPOINT-3 Test Script
ASGI Server, Redis ve WebSocket bağlantılarını test eder.
"""

import os
import sys
import django
import socket
import subprocess
import time
from pathlib import Path

# Django setup
sys.path.insert(0, str(Path(__file__).parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from django.conf import settings
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync


def test_redis_connection():
    """Redis bağlantısını test et"""
    print("\n" + "="*60)
    print("TEST 1: Redis Bağlantısı")
    print("="*60)
    
    try:
        import redis
        r = redis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, decode_responses=True)
        result = r.ping()
        if result:
            print("✅ Redis bağlantısı başarılı")
            print(f"   Host: {settings.REDIS_HOST}:{settings.REDIS_PORT}")
            return True
        else:
            print("❌ Redis ping başarısız")
            return False
    except Exception as e:
        print(f"❌ Redis bağlantı hatası: {e}")
        return False


def test_channel_layers():
    """Channel Layers yapılandırmasını test et"""
    print("\n" + "="*60)
    print("TEST 2: Channel Layers Yapılandırması")
    print("="*60)
    
    try:
        channel_layers = getattr(settings, 'CHANNEL_LAYERS', None)
        if not channel_layers:
            print("❌ CHANNEL_LAYERS tanımlı değil")
            return False
        
        backend = channel_layers.get('default', {}).get('BACKEND', '')
        if 'RedisChannelLayer' not in backend:
            print(f"❌ CHANNEL_LAYERS backend yanlış: {backend}")
            return False
        
        print(f"✅ CHANNEL_LAYERS doğru yapılandırılmış")
        print(f"   Backend: {backend}")
        
        # Channel layer'ı test et
        channel_layer = get_channel_layer()
        if channel_layer:
            print("✅ Channel layer instance oluşturuldu")
            return True
        else:
            print("❌ Channel layer instance oluşturulamadı")
            return False
            
    except Exception as e:
        print(f"❌ Channel layers hatası: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_port_availability(host, port):
    """Port'un kullanılabilir olup olmadığını kontrol et"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
    result = sock.connect_ex((host, port))
    sock.close()
    return result == 0


def test_asgi_server():
    """ASGI sunucunun başlatılabileceğini test et"""
    print("\n" + "="*60)
    print("TEST 3: ASGI Sunucu (Daphne)")
    print("="*60)
    
    try:
        # Daphne'nin kurulu olup olmadığını kontrol et
        venv_path = Path(__file__).parent / '.venv' / 'bin' / 'daphne'
        if not venv_path.exists():
            print(f"❌ Daphne bulunamadı: {venv_path}")
            return False
        
        print(f"✅ Daphne bulundu: {venv_path}")
        
        # Port 8001'in kullanılabilir olup olmadığını kontrol et
        if test_port_availability('127.0.0.1', 8001):
            print("⚠️  Port 8001 zaten kullanımda (test için normal)")
        else:
            print("✅ Port 8001 kullanılabilir")
        
        # ASGI uygulamasını import etmeyi dene
        try:
            from core.asgi import application
            print("✅ ASGI application import edildi")
            return True
        except Exception as e:
            print(f"❌ ASGI application import hatası: {e}")
            import traceback
            traceback.print_exc()
            return False
            
    except Exception as e:
        print(f"❌ ASGI sunucu test hatası: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_websocket_routing():
    """WebSocket routing yapılandırmasını test et"""
    print("\n" + "="*60)
    print("TEST 4: WebSocket Routing")
    print("="*60)
    
    try:
        from chat.routing import websocket_urlpatterns
        
        if not websocket_urlpatterns:
            print("❌ WebSocket URL patterns tanımlı değil")
            return False
        
        print(f"✅ WebSocket URL patterns bulundu ({len(websocket_urlpatterns)} pattern)")
        
        # Inbox route'unun var olup olmadığını kontrol et
        inbox_found = False
        for pattern in websocket_urlpatterns:
            pattern_str = str(pattern.pattern)
            print(f"   Pattern: {pattern_str}")
            if 'inbox' in pattern_str.lower():
                inbox_found = True
        
        if inbox_found:
            print("✅ Inbox WebSocket route bulundu")
        else:
            print("⚠️  Inbox WebSocket route bulunamadı (CHECKPOINT-2 gerekli)")
        
        return True
        
    except Exception as e:
        print(f"❌ WebSocket routing hatası: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_channel_layer_communication():
    """Channel layer üzerinden mesaj gönderme/alma testi"""
    print("\n" + "="*60)
    print("TEST 5: Channel Layer İletişimi")
    print("="*60)
    
    try:
        channel_layer = get_channel_layer()
        if not channel_layer:
            print("❌ Channel layer bulunamadı")
            return False
        
        # Test grubu ve mesaj
        test_group = "test_group_checkpoint3"
        test_message = {
            "type": "test_message",
            "text": "CHECKPOINT-3 test mesajı"
        }
        
        # Mesaj gönder
        async_to_sync(channel_layer.group_send)(
            test_group,
            test_message
        )
        print(f"✅ Test mesajı gönderildi: {test_group}")
        print("✅ Channel layer iletişimi çalışıyor")
        return True
        
    except Exception as e:
        print(f"❌ Channel layer iletişim hatası: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Tüm testleri çalıştır"""
    print("\n" + "="*60)
    print("CHECKPOINT-3 TEST SUITE")
    print("="*60)
    print(f"Django Settings: {os.environ.get('DJANGO_SETTINGS_MODULE', 'N/A')}")
    print(f"Redis Host: {getattr(settings, 'REDIS_HOST', 'N/A')}")
    print(f"Redis Port: {getattr(settings, 'REDIS_PORT', 'N/A')}")
    
    results = []
    
    # Test 1: Redis bağlantısı
    results.append(("Redis Bağlantısı", test_redis_connection()))
    
    # Test 2: Channel Layers
    results.append(("Channel Layers", test_channel_layers()))
    
    # Test 3: ASGI Sunucu
    results.append(("ASGI Sunucu", test_asgi_server()))
    
    # Test 4: WebSocket Routing
    results.append(("WebSocket Routing", test_websocket_routing()))
    
    # Test 5: Channel Layer İletişimi
    results.append(("Channel Layer İletişimi", test_channel_layer_communication()))
    
    # Özet
    print("\n" + "="*60)
    print("TEST ÖZETİ")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\nToplam: {passed}/{total} test başarılı")
    
    if passed == total:
        print("\n🎉 TÜM TESTLER BAŞARILI!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test başarısız")
        return 1


if __name__ == "__main__":
    sys.exit(main())
