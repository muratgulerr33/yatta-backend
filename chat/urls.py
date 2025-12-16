from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views_api import ConversationViewSet, MessageViewSet

router = DefaultRouter()
router.register(r"conversations", ConversationViewSet, basename="chat-conversation")
router.register(r"messages", MessageViewSet, basename="chat-message")

urlpatterns = [
    path("", include(router.urls)),
]
