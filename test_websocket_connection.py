#!/usr/bin/env python3
"""
WebSocket bağlantı testi
Daphne sunucusu çalışırken WebSocket handshake'i test eder.
"""

import asyncio
import websockets
import json
import sys
from pathlib import Path

# Test URL'i
WS_URL = "ws://127.0.0.1:8001/ws/chat/inbox/"


async def test_websocket_connection():
    """WebSocket bağlantısını test et"""
    print(f"\n{'='*60}")
    print("WebSocket Bağlantı Testi")
    print(f"{'='*60}")
    print(f"URL: {WS_URL}")
    print("\n⚠️  NOT: Bu test için Daphne sunucusunun çalışıyor olması gerekir")
    print("   Komut: daphne -b 127.0.0.1 -p 8001 core.asgi:application")
    print("\nBağlanılıyor...")
    
    try:
        # WebSocket bağlantısı aç
        async with websockets.connect(WS_URL) as websocket:
            print("✅ WebSocket bağlantısı başarılı!")
            print("   Status: Connected")
            
            # Bağlantı bilgilerini al
            print(f"\nBağlantı Detayları:")
            print(f"   Remote Address: {websocket.remote_address}")
            print(f"   Local Address: {websocket.local_address}")
            
            # Test mesajı gönder (eğer consumer kabul ediyorsa)
            test_message = {
                "type": "ping",
                "message": "test"
            }
            
            try:
                await websocket.send(json.dumps(test_message))
                print(f"\n✅ Test mesajı gönderildi: {test_message}")
                
                # Yanıt bekle (timeout: 5 saniye)
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    print(f"✅ Yanıt alındı: {response}")
                except asyncio.TimeoutError:
                    print("⚠️  Yanıt alınamadı (timeout - bu normal olabilir)")
                    
            except Exception as e:
                print(f"⚠️  Mesaj gönderme hatası (normal olabilir): {e}")
            
            # Bağlantıyı kapat
            await websocket.close()
            print("\n✅ WebSocket bağlantısı kapatıldı")
            return True
            
    except websockets.exceptions.InvalidStatusCode as e:
        print(f"\n❌ WebSocket bağlantı hatası: {e}")
        print(f"   Status Code: {e.status_code}")
        if e.status_code == 404:
            print("   → Route bulunamadı. Routing yapılandırmasını kontrol edin.")
        elif e.status_code == 403:
            print("   → Yetkilendirme hatası. Auth middleware'i kontrol edin.")
        return False
        
    except ConnectionRefusedError:
        print(f"\n❌ Bağlantı reddedildi")
        print("   → Daphne sunucusu çalışmıyor olabilir")
        print("   → Port 8001 dinlenmiyor olabilir")
        return False
        
    except Exception as e:
        print(f"\n❌ Beklenmeyen hata: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Ana test fonksiyonu"""
    success = await test_websocket_connection()
    
    print(f"\n{'='*60}")
    if success:
        print("✅ WebSocket testi başarılı!")
        return 0
    else:
        print("❌ WebSocket testi başarısız")
        print("\nKontrol Listesi:")
        print("1. Daphne sunucusu çalışıyor mu?")
        print("   → daphne -b 127.0.0.1 -p 8001 core.asgi:application")
        print("2. Port 8001 dinleniyor mu?")
        print("   → lsof -i :8001 veya netstat -an | grep 8001")
        print("3. WebSocket routing doğru mu?")
        print("   → chat/routing.py dosyasını kontrol edin")
        return 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⚠️  Test kullanıcı tarafından iptal edildi")
        sys.exit(1)
