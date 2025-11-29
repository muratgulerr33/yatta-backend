# main_app/urls_api.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views_api import (
    ListingViewSet, ListingMediaViewSet, BookingProductViewSet, BookingSlotViewSet, BookingOrderViewSet,
    PartnerPublicProfileView, FavoriteViewSet
)

router = DefaultRouter()
router.register(r"listings", ListingViewSet, basename="listing")
router.register(r"listing-media", ListingMediaViewSet, basename="listing-media")
router.register(r"booking-products", BookingProductViewSet, basename="booking-product")
router.register(r"booking-slots", BookingSlotViewSet, basename="booking-slot")
router.register(r"orders", BookingOrderViewSet, basename="order")
router.register(r"favorites", FavoriteViewSet, basename="favorite")

urlpatterns = [
    path("", include(router.urls)),
    path("partners/<slug:slug>/", PartnerPublicProfileView.as_view(), name="partner-public-profile"),
]

