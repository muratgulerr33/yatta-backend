"""
ASGI config for core project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os

# Django settings'i önce configure et
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")

# Django ASGI application'ı yükle (settings yüklendikten sonra)
from django.core.asgi import get_asgi_application
django_asgi_app = get_asgi_application()

# Django yüklendikten sonra Channels ve custom middleware'leri import et
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from core.channels_auth import JWTAuthMiddlewareStack
import chat.routing  # Artık aktif

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": JWTAuthMiddlewareStack(
            URLRouter(
                chat.routing.websocket_urlpatterns
            )
        ),
    }
)
