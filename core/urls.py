"""
URL configuration for core project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('health/', include('health.urls')),
    path('api/ai/', include('ai.urls')),
    path('api/v1/', include('main_app.urls_api')),
    path('api/v1/accounts/', include('accounts.urls')),
    path('api/v1/chat/', include('chat.urls')),
    path('api/v1/rtc/', include('rtc.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
