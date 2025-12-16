"""
Django Channels için JWT Cookie tabanlı WebSocket Authentication Middleware.
CookieJWTAuthentication ile aynı mantığı kullanır.
"""
from __future__ import annotations

from typing import Callable, Awaitable, Dict, Any
from http import cookies
import json
import os
from datetime import datetime

from asgiref.sync import sync_to_async
from channels.middleware import BaseMiddleware
from channels.auth import AuthMiddlewareStack
from django.contrib.auth.models import AnonymousUser
from django.conf import settings

from core.authentication import get_user_from_jwt_token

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


async def get_user_from_scope(scope: Dict[str, Any]) -> Any:
    """
    WebSocket scope içindeki Cookie header'dan JWT'yi okuyup
    CookieJWTAuthentication ile aynı mantıkla User döndürür.
    
    Returns:
        User instance veya AnonymousUser()
    """
    # #region agent log
    path = scope.get('path', 'unknown')
    origin = None
    host = None
    for key, value in scope.get("headers", []):
        if isinstance(key, bytes):
            if key.lower() == b"origin":
                origin = value.decode("utf-8") if isinstance(value, bytes) else str(value)
            elif key.lower() == b"host":
                host = value.decode("utf-8") if isinstance(value, bytes) else str(value)
        elif isinstance(key, str):
            if key.lower() == "origin":
                origin = value.decode("utf-8") if isinstance(value, bytes) else str(value)
            elif key.lower() == "host":
                host = value.decode("utf-8") if isinstance(value, bytes) else str(value)
    _write_debug_log(
        "channels_auth.py:27",
        "WS handshake started",
        {"path": path, "origin": origin, "host": host},
        "A"
    )
    # #endregion
    
    # Headers'dan cookie'yi al
    headers = dict(scope.get("headers", []))
    
    # Headers dict'te key'ler byte olabilir, normalize et
    cookie_header = None
    for key, value in headers.items():
        if isinstance(key, bytes):
            if key.lower() == b"cookie":
                cookie_header = value
                break
        elif isinstance(key, str) and key.lower() == "cookie":
            cookie_header = value
            break
    
    # #region agent log
    if not cookie_header:
        _write_debug_log(
            "channels_auth.py:42",
            "No cookie header found in WS request",
            {"path": path},
            "A"
        )
    # #endregion
    
    if not cookie_header:
        print("[WS AUTH] No cookie header found")
        return AnonymousUser()
    
    # Byte ise decode et
    if isinstance(cookie_header, bytes):
        raw_cookie = cookie_header.decode("utf-8")
    else:
        raw_cookie = str(cookie_header)
    
    # #region agent log
    _write_debug_log(
        "channels_auth.py:51",
        "Cookie header received",
        {"path": path, "cookie_length": len(raw_cookie), "cookie_preview": raw_cookie[:100]},
        "B"
    )
    # #endregion
    
    print(f"[WS AUTH] Cookie header: {raw_cookie[:100]}...")  # DEBUG
    
    if not raw_cookie:
        print("[WS AUTH] Empty cookie header")
        return AnonymousUser()
    
    # Cookie'yi parse et
    jar = cookies.SimpleCookie()
    try:
        jar.load(raw_cookie)
    except (cookies.CookieError, ValueError) as e:
        # #region agent log
        _write_debug_log(
            "channels_auth.py:62",
            "Cookie parse error",
            {"path": path, "error": str(e)},
            "B"
        )
        # #endregion
        print(f"[WS AUTH] Cookie parse error: {e}")
        return AnonymousUser()
    
    # CookieJWTAuthentication ile aynı cookie adını kullan: 'yatta_access'
    cookie_name = 'yatta_access'
    morsel = jar.get(cookie_name)
    
    if not morsel or not morsel.value:
        # #region agent log
        _write_debug_log(
            "channels_auth.py:70",
            f"Cookie '{cookie_name}' not found or empty",
            {"path": path, "cookie_name": cookie_name, "available_cookies": list(jar.keys())},
            "B"
        )
        # #endregion
        print(f"[WS AUTH] Cookie '{cookie_name}' not found or empty")
        return AnonymousUser()
    
    token = morsel.value
    short_token = f"{token[:16]}..." if len(token) > 16 else token
    
    # #region agent log
    _write_debug_log(
        "channels_auth.py:74",
        "Token extracted from cookie",
        {"path": path, "token_preview": short_token},
        "C"
    )
    # #endregion
    
    print(f"[WS AUTH] Token found: {token[:20]}...")  # DEBUG
    
    # Helper fonksiyonu kullanarak user'ı getir
    try:
        user = await sync_to_async(get_user_from_jwt_token)(token)
        if user is None:
            # #region agent log
            _write_debug_log(
                "channels_auth.py:79",
                "User not found from token",
                {"path": path, "token_preview": short_token},
                "C"
            )
            # #endregion
            print("[WS AUTH] User not found from token")
            return AnonymousUser()
        
        # #region agent log
        _write_debug_log(
            "channels_auth.py:82",
            "User authenticated successfully",
            {"path": path, "user_id": user.id, "username": user.username},
            "D"
        )
        # #endregion
        
        print(f"[WS AUTH] User authenticated: {user.id} ({user.username})")
        return user
    except Exception as e:
        # #region agent log
        _write_debug_log(
            "channels_auth.py:87",
            "Error getting user from token",
            {"path": path, "error": str(e), "error_type": type(e).__name__},
            "C"
        )
        # #endregion
        # Token decode hatası veya user lookup hatası
        print(f"[WS AUTH] Error getting user from token: {e}")
        return AnonymousUser()


class JWTAuthMiddleware(BaseMiddleware):
    """
    Channels BaseMiddleware türevi:
    - WebSocket scope'undan cookie'yi okur,
    - JWT'den user'ı bulur,
    - scope['user'] içine yazar.
    """
    
    async def __call__(
        self, 
        scope: Dict[str, Any], 
        receive: Callable, 
        send: Callable
    ) -> Awaitable[None]:
        scope = dict(scope)
        scope["user"] = await get_user_from_scope(scope)
        return await super().__call__(scope, receive, send)


def JWTAuthMiddlewareStack(inner):
    """
    AuthMiddlewareStack ile beraber çalışacak stack:
    - Önce JWT cookie ile user belirlenir,
    - Gerekirse session auth vs. de devrede kalır.
    """
    from channels.sessions import CookieMiddleware, SessionMiddlewareStack
    return CookieMiddleware(SessionMiddlewareStack(JWTAuthMiddleware(inner)))
