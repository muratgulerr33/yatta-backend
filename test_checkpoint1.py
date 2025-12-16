#!/usr/bin/env python
"""
CHECKPOINT-1 Test Script
Redis Channel Layer yapılandırmasını test eder.
"""
import os
import sys
import json
from datetime import datetime

# #region agent log
DEBUG_LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.cursor', 'debug.log')

def _write_debug_log(location: str, message: str, data: dict, hypothesis_id: str = None):
    """Write NDJSON log entry to debug.log"""
    try:
        log_entry = {
            "id": f"log_{int(datetime.now().timestamp() * 1000)}",
            "timestamp": int(datetime.now().timestamp() * 1000),
            "location": location,
            "message": message,
            "data": data,
            "sessionId": "checkpoint1-test",
            "runId": "run1",
        }
        if hypothesis_id:
            log_entry["hypothesisId"] = hypothesis_id
        
        with open(DEBUG_LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
    except Exception as e:
        print(f"[LOG ERROR] {e}")
# #endregion

def test_channels_redis_import():
    """Hypothesis A: channels-redis modülü yüklü mü?"""
    # #region agent log
    _write_debug_log(
        "test_checkpoint1.py:test_channels_redis_import",
        "Testing channels-redis import",
        {},
        "A"
    )
    # #endregion
    
    try:
        import channels_redis
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_channels_redis_import",
            "channels-redis imported successfully",
            {"version": getattr(channels_redis, '__version__', 'unknown')},
            "A"
        )
        # #endregion
        print("✅ channels-redis modülü yüklü")
        return True
    except ImportError as e:
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_channels_redis_import",
            "channels-redis import failed",
            {"error": str(e), "error_type": type(e).__name__},
            "A"
        )
        # #endregion
        print(f"❌ channels-redis modülü yüklü değil: {e}")
        return False

def test_redis_connection():
    """Hypothesis B: Redis server çalışıyor mu?"""
    # #region agent log
    _write_debug_log(
        "test_checkpoint1.py:test_redis_connection",
        "Testing Redis connection",
        {},
        "B"
    )
    # #endregion
    
    try:
        import redis
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_redis_connection",
            "redis module imported",
            {},
            "B"
        )
        # #endregion
        
        redis_host = os.getenv('REDIS_HOST', '127.0.0.1')
        redis_port = int(os.getenv('REDIS_PORT', '6379'))
        
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_redis_connection",
            "Redis connection params",
            {"host": redis_host, "port": redis_port},
            "B"
        )
        # #endregion
        
        r = redis.Redis(host=redis_host, port=redis_port, socket_connect_timeout=2)
        result = r.ping()
        
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_redis_connection",
            "Redis ping result",
            {"result": result, "host": redis_host, "port": redis_port},
            "B"
        )
        # #endregion
        
        print(f"✅ Redis bağlantısı başarılı ({redis_host}:{redis_port})")
        return True
    except ImportError:
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_redis_connection",
            "redis module not found (optional)",
            {},
            "B"
        )
        # #endregion
        print("⚠️  redis modülü yüklü değil (opsiyonel, channels-redis kendi redis'ini kullanır)")
        return None  # Opsiyonel
    except Exception as e:
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_redis_connection",
            "Redis connection failed",
            {"error": str(e), "error_type": type(e).__name__},
            "B"
        )
        # #endregion
        print(f"❌ Redis bağlantısı başarısız: {e}")
        return False

def test_django_settings():
    """Hypothesis C: Django settings yüklenebilir mi ve CHANNEL_LAYERS doğru mu?"""
    # #region agent log
    _write_debug_log(
        "test_checkpoint1.py:test_django_settings",
        "Testing Django settings load",
        {},
        "C"
    )
    # #endregion
    
    try:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
        import django
        django.setup()
        
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_django_settings",
            "Django setup completed",
            {},
            "C"
        )
        # #endregion
        
        from django.conf import settings
        
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_django_settings",
            "Checking CHANNEL_LAYERS config",
            {},
            "C"
        )
        # #endregion
        
        channel_layers = getattr(settings, 'CHANNEL_LAYERS', None)
        
        if not channel_layers:
            # #region agent log
            _write_debug_log(
                "test_checkpoint1.py:test_django_settings",
                "CHANNEL_LAYERS not found",
                {},
                "C"
            )
            # #endregion
            print("❌ CHANNEL_LAYERS tanımlı değil")
            return False
        
        default_layer = channel_layers.get('default', {})
        backend = default_layer.get('BACKEND', '')
        config = default_layer.get('CONFIG', {})
        hosts = config.get('hosts', [])
        
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_django_settings",
            "CHANNEL_LAYERS config details",
            {
                "backend": backend,
                "hosts": str(hosts),
                "redis_host": getattr(settings, 'REDIS_HOST', None),
                "redis_port": getattr(settings, 'REDIS_PORT', None)
            },
            "C"
        )
        # #endregion
        
        if 'RedisChannelLayer' not in backend:
            # #region agent log
            _write_debug_log(
                "test_checkpoint1.py:test_django_settings",
                "CHANNEL_LAYERS backend is not RedisChannelLayer",
                {"backend": backend},
                "C"
            )
            # #endregion
            print(f"❌ CHANNEL_LAYERS backend yanlış: {backend}")
            return False
        
        print(f"✅ CHANNEL_LAYERS doğru yapılandırılmış: {backend}")
        print(f"   Hosts: {hosts}")
        return True
        
    except Exception as e:
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_django_settings",
            "Django settings load failed",
            {"error": str(e), "error_type": type(e).__name__},
            "C"
        )
        # #endregion
        print(f"❌ Django settings yüklenemedi: {e}")
        return False

def test_channel_layer_connection():
    """Hypothesis D: Channel layer bağlantısı yapılabilir mi?"""
    # #region agent log
    _write_debug_log(
        "test_checkpoint1.py:test_channel_layer_connection",
        "Testing channel layer connection",
        {},
        "D"
    )
    # #endregion
    
    try:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
        import django
        django.setup()
        
        from channels.layers import get_channel_layer
        
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_channel_layer_connection",
            "Getting channel layer",
            {},
            "D"
        )
        # #endregion
        
        channel_layer = get_channel_layer()
        
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_channel_layer_connection",
            "Channel layer obtained",
            {"layer_type": type(channel_layer).__name__},
            "D"
        )
        # #endregion
        
        # Test mesajı göndermeyi dene (async olduğu için sadece layer'ın varlığını kontrol et)
        print(f"✅ Channel layer başarıyla alındı: {type(channel_layer).__name__}")
        return True
        
    except Exception as e:
        # #region agent log
        _write_debug_log(
            "test_checkpoint1.py:test_channel_layer_connection",
            "Channel layer connection failed",
            {"error": str(e), "error_type": type(e).__name__},
            "D"
        )
        # #endregion
        print(f"❌ Channel layer bağlantısı başarısız: {e}")
        return False

def main():
    print("=" * 60)
    print("CHECKPOINT-1 Test: Redis Channel Layer")
    print("=" * 60)
    print()
    
    results = {}
    
    # Test 1: channels-redis import
    print("1. channels-redis modülü kontrolü...")
    results['channels_redis'] = test_channels_redis_import()
    print()
    
    # Test 2: Redis connection
    print("2. Redis bağlantısı kontrolü...")
    results['redis'] = test_redis_connection()
    print()
    
    # Test 3: Django settings
    print("3. Django settings kontrolü...")
    results['django_settings'] = test_django_settings()
    print()
    
    # Test 4: Channel layer connection
    print("4. Channel layer bağlantısı kontrolü...")
    results['channel_layer'] = test_channel_layer_connection()
    print()
    
    # Özet
    print("=" * 60)
    print("TEST ÖZETİ")
    print("=" * 60)
    
    all_passed = all(v for v in results.values() if v is not None)
    
    for test_name, result in results.items():
        status = "✅" if result else ("⚠️" if result is None else "❌")
        print(f"{status} {test_name}: {result}")
    
    if all_passed:
        print()
        print("✅ TÜM TESTLER BAŞARILI!")
        return 0
    else:
        print()
        print("❌ BAZI TESTLER BAŞARISIZ!")
        return 1

if __name__ == '__main__':
    sys.exit(main())
