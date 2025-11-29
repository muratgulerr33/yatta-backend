from django.urls import path
from .views import RelayAPIView

urlpatterns = [
    path("relay/", RelayAPIView.as_view(), name="ai-relay"),
]


