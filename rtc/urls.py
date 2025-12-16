from django.urls import path
from .views import get_livekit_token

urlpatterns = [
    path('livekit/token/', get_livekit_token, name='livekit-token'),
]






