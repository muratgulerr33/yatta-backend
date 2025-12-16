"""
Custom JWT Authentication that reads tokens from cookies.
Falls back to Authorization header if cookie is not present.
"""
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import UntypedToken
from django.conf import settings


class CookieJWTAuthentication(JWTAuthentication):
    """
    JWT Authentication that reads access token from HttpOnly cookie.
    Cookie name: 'yatta_access'
    Falls back to Authorization header if cookie is not present.
    """
    
    def authenticate(self, request):
        """
        Returns a two-tuple of (User, token) if authentication succeeds,
        or None otherwise.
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
                "location": "authentication.py:authenticate:entry",
                "message": "CookieJWTAuthentication.authenticate called",
                "data": {
                    "path": request.path,
                    "method": request.method,
                    "cookies_keys": list(request.COOKIES.keys()),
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
        
        # First, try to get token from cookie
        cookie_token = self.get_token_from_cookie(request)
        
        # #region agent log
        try:
            log_entry = {
                "id": f"log_{int(datetime.now().timestamp() * 1000)}",
                "timestamp": int(datetime.now().timestamp() * 1000),
                "location": "authentication.py:authenticate:cookie_check",
                "message": "Cookie token extracted",
                "data": {
                    "cookie_token_exists": cookie_token is not None,
                    "cookie_token_preview": cookie_token[:20] + "..." if cookie_token else None,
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
        
        if cookie_token:
            try:
                # Validate token from cookie
                validated_token = self.get_validated_token(cookie_token)
                user = self.get_user(validated_token)
                
                # #region agent log
                try:
                    log_entry = {
                        "id": f"log_{int(datetime.now().timestamp() * 1000)}",
                        "timestamp": int(datetime.now().timestamp() * 1000),
                        "location": "authentication.py:authenticate:success",
                        "message": "Authentication successful",
                        "data": {
                            "user_id": user.id if user else None,
                            "user_authenticated": user.is_authenticated if user else False,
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
                
                return (user, validated_token)
            except (InvalidToken, TokenError) as e:
                # Cookie token is invalid, try header as fallback
                # #region agent log
                try:
                    log_entry = {
                        "id": f"log_{int(datetime.now().timestamp() * 1000)}",
                        "timestamp": int(datetime.now().timestamp() * 1000),
                        "location": "authentication.py:authenticate:token_error",
                        "message": "Token validation failed",
                        "data": {
                            "error": str(e),
                            "error_type": type(e).__name__,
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
                pass
        
        # Fallback to Authorization header (parent class behavior)
        result = super().authenticate(request)
        
        # #region agent log
        try:
            log_entry = {
                "id": f"log_{int(datetime.now().timestamp() * 1000)}",
                "timestamp": int(datetime.now().timestamp() * 1000),
                "location": "authentication.py:authenticate:fallback",
                "message": "Fell back to header auth",
                "data": {
                    "result": result is not None,
                    "user_id": result[0].id if result and result[0] else None,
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
        
        return result
    
    def get_token_from_cookie(self, request):
        """
        Extracts the JWT token from the 'yatta_access' cookie.
        Returns None if cookie is not present.
        """
        cookie_name = 'yatta_access'
        cookie_value = request.COOKIES.get(cookie_name, None)
        
        # #region agent log
        import json
        import os
        from datetime import datetime
        DEBUG_LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.cursor', 'debug.log')
        try:
            log_entry = {
                "id": f"log_{int(datetime.now().timestamp() * 1000)}",
                "timestamp": int(datetime.now().timestamp() * 1000),
                "location": "authentication.py:get_token_from_cookie",
                "message": "Cookie extraction",
                "data": {
                    "cookie_name": cookie_name,
                    "cookie_value_exists": cookie_value is not None,
                    "cookie_value_preview": cookie_value[:30] + "..." if cookie_value else None,
                    "all_cookies": list(request.COOKIES.keys()),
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
        
        return cookie_value
    
    def get_validated_token(self, raw_token):
        """
        Validates an encoded JSON web token and returns a validated token
        wrapper object.
        """
        try:
            return UntypedToken(raw_token)
        except TokenError as e:
            raise InvalidToken(f"Token is invalid or expired: {str(e)}")


def get_user_from_jwt_token(raw_token: str):
    """
    CookieJWTAuthentication ile aynı mantıkla JWT'yi verify eder
    ve ilgili User instance'ını döndürür. Hata durumunda None döner.
    
    WebSocket middleware için kullanılır.
    """
    from django.contrib.auth import get_user_model
    
    User = get_user_model()
    
    try:
        # Token'ı validate et (UntypedToken kullanarak)
        validated_token = UntypedToken(raw_token)
    except (InvalidToken, TokenError) as e:
        print(f"[JWT] Token validation error: {e}")
        return None
    
    # Payload'dan user_id'yi al (SimpleJWT default: 'user_id')
    # Eğer settings'te USER_ID_CLAIM varsa onu kullan, yoksa 'user_id'
    user_id_claim = getattr(
        settings.SIMPLE_JWT, 
        'USER_ID_CLAIM', 
        'user_id'
    )
    
    user_id = validated_token.get(user_id_claim)
    if not user_id:
        print(f"[JWT] User ID claim '{user_id_claim}' not found in token")
        return None
    
    # User'ı getir (is_active kontrolü ile)
    try:
        user = User.objects.get(id=user_id, is_active=True)
        return user
    except User.DoesNotExist:
        print(f"[JWT] User with ID {user_id} not found or inactive")
        return None
    except Exception as e:
        print(f"[JWT] Unexpected error getting user: {e}")
        return None

