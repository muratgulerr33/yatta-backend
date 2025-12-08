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
        # First, try to get token from cookie
        cookie_token = self.get_token_from_cookie(request)
        
        if cookie_token:
            try:
                # Validate token from cookie
                validated_token = self.get_validated_token(cookie_token)
                user = self.get_user(validated_token)
                return (user, validated_token)
            except (InvalidToken, TokenError):
                # Cookie token is invalid, try header as fallback
                pass
        
        # Fallback to Authorization header (parent class behavior)
        return super().authenticate(request)
    
    def get_token_from_cookie(self, request):
        """
        Extracts the JWT token from the 'yatta_access' cookie.
        Returns None if cookie is not present.
        """
        cookie_name = 'yatta_access'
        return request.COOKIES.get(cookie_name, None)
    
    def get_validated_token(self, raw_token):
        """
        Validates an encoded JSON web token and returns a validated token
        wrapper object.
        """
        try:
            return UntypedToken(raw_token)
        except TokenError as e:
            raise InvalidToken(f"Token is invalid or expired: {str(e)}")

