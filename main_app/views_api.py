# main_app/views_api.py
from rest_framework import viewsets, status, serializers
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.generics import RetrieveAPIView
from django.db import transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404

from core.permissions import (
    IsAdmin, IsSellerBooking, IsSellerListing, IsBuyer, _role_slug
)
from .models import (
    Listing, ListingMedia, ListingStatus,
    BookingProduct, BookingSlot, BookingOrder, PartnerProfile, Favorite
)
from .serializers import (
    ListingSerializer, ListingMediaSerializer, BookingProductSerializer,
    BookingSlotSerializer, BookingOrderSerializer, PartnerPublicProfileSerializer,
    FavoriteSerializer
)

class ListingViewSet(viewsets.ModelViewSet):
    serializer_class = ListingSerializer
    lookup_field = "slug"

    def get_queryset(self):
        qs = Listing.objects.prefetch_related("media").all()
        if self.action in ("list", "retrieve"):
            qs = qs.filter(status=ListingStatus.PUBLISHED)
            
            # Filtreleme parametreleri
            boat_type = self.request.query_params.get("boat_type")
            if boat_type:
                qs = qs.filter(boat_type=boat_type)
            
            location_province = self.request.query_params.get("location_province")
            if location_province:
                qs = qs.filter(location_province=location_province)
            
            price_on_request = self.request.query_params.get("price_on_request")
            if price_on_request is not None:
                price_on_request_bool = price_on_request.lower() in ("true", "1", "yes")
                qs = qs.filter(price_on_request=price_on_request_bool)
            
            min_price = self.request.query_params.get("min_price")
            if min_price:
                try:
                    qs = qs.filter(price__gte=float(min_price))
                except (ValueError, TypeError):
                    pass
            
            max_price = self.request.query_params.get("max_price")
            if max_price:
                try:
                    qs = qs.filter(price__lte=float(max_price))
                except (ValueError, TypeError):
                    pass
            
            year_built_min = self.request.query_params.get("year_built_min")
            if year_built_min:
                try:
                    qs = qs.filter(year_built__gte=int(year_built_min))
                except (ValueError, TypeError):
                    pass
            
            year_built_max = self.request.query_params.get("year_built_max")
            if year_built_max:
                try:
                    qs = qs.filter(year_built__lte=int(year_built_max))
                except (ValueError, TypeError):
                    pass
            
            return qs
        # Mutasyonlarda sadece KENDİ ilanları
        if self.request.user.is_authenticated:
            return qs.filter(owner=self.request.user)
        return qs.none()

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated(), IsSellerListing()]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated, IsSellerListing])
    def mine(self, request):
        qs = Listing.objects.filter(owner=request.user)
        page = self.paginate_queryset(qs)
        ser = self.get_serializer(page or qs, many=True)
        return self.get_paginated_response(ser.data) if page is not None else Response(ser.data)

class ListingMediaViewSet(viewsets.ModelViewSet):
    serializer_class = ListingMediaSerializer

    def get_queryset(self):
        qs = ListingMedia.objects.select_related("listing").all()
        listing_id = self.request.query_params.get("listing")
        if listing_id:
            qs = qs.filter(listing_id=listing_id)
        return qs

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated(), IsSellerListing()]

    def perform_create(self, serializer):
        listing = serializer.validated_data.get("listing")
        if listing and listing.owner != self.request.user:
            raise serializers.ValidationError("Bu ilan size ait değil; medya ekleyemezsiniz.")
        
        # is_cover kontrolü: Yeni kayıt is_cover=True ise, mevcut is_cover=True kayıtları False yap
        is_cover = serializer.validated_data.get("is_cover", False)
        if is_cover:
            ListingMedia.objects.filter(listing=listing, is_cover=True).update(is_cover=False)
        
        # order otomatik set etme
        order = serializer.validated_data.get("order")
        if order is None:
            max_order = ListingMedia.objects.filter(listing=listing).aggregate(
                max_order=Max("order")
            )["max_order"] or 0
            serializer.validated_data["order"] = max_order + 1
        
        serializer.save()
    
    def perform_update(self, serializer):
        listing = serializer.instance.listing
        if listing.owner != self.request.user:
            raise serializers.ValidationError("Bu ilan size ait değil; medya güncelleyemezsiniz.")
        
        # is_cover=True yapılırsa, aynı listing'deki diğer medyaların is_cover=False yapılması
        is_cover = serializer.validated_data.get("is_cover")
        if is_cover is True:
            ListingMedia.objects.filter(
                listing=listing,
                is_cover=True
            ).exclude(pk=serializer.instance.pk).update(is_cover=False)
        
        serializer.save()

class BookingProductViewSet(viewsets.ModelViewSet):
    serializer_class = BookingProductSerializer

    def get_queryset(self):
        qs = BookingProduct.objects.all()
        if self.action in ("list", "retrieve"):
            return qs.filter(status=ListingStatus.PUBLISHED)
        if self.request.user.is_authenticated:
            return qs.filter(owner=self.request.user)
        return qs.none()

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated(), IsSellerBooking()]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated, IsSellerBooking])
    def mine(self, request):
        qs = BookingProduct.objects.filter(owner=request.user)
        page = self.paginate_queryset(qs)
        ser = self.get_serializer(page or qs, many=True)
        return self.get_paginated_response(ser.data) if page is not None else Response(ser.data)

class BookingSlotViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSlotSerializer

    def get_queryset(self):
        qs = BookingSlot.objects.select_related("product")
        # Basit filtre: ?product=<id>
        product_id = self.request.query_params.get("product")
        if product_id:
            qs = qs.filter(product_id=product_id)
        if self.action in ("list", "retrieve"):
            return qs.filter(is_active=True)
        # Mutasyonlarda yalnızca ürün sahibinin slotları
        if self.request.user.is_authenticated:
            return qs.filter(product__owner=self.request.user)
        return qs.none()

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated(), IsSellerBooking()]

class BookingOrderViewSet(viewsets.ModelViewSet):
    serializer_class = BookingOrderSerializer

    def get_queryset(self):
        qs = BookingOrder.objects.select_related("buyer", "product", "slot")
        role = _role_slug(self.request.user) if self.request.user.is_authenticated else None
        if role == "admin":
            return qs
        if role == "buyer":
            return qs.filter(buyer=self.request.user)
        # Satıcılar sipariş listelerini bu sürümde görmüyor (ileride eklenebilir)
        if self.request.user.is_authenticated:
            return qs.none()
        return qs.none()

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            # Sadece buyer (ve admin) kendi siparişlerini görebilir
            return [IsAuthenticated(), IsBuyer()]
        # Oluşturma da buyer'a özel
        if self.action == "create":
            return [IsAuthenticated(), IsBuyer()]
        # İptal/iade vb. ileri aşamada kısıtlanacak
        return [IsAuthenticated(), IsBuyer()]

    @transaction.atomic
    def perform_create(self, serializer):
        order = serializer.save(buyer=self.request.user)
        slot = order.slot
        if slot and slot.is_active and slot.remaining and slot.remaining > 0:
            slot.remaining = max(0, slot.remaining - 1)
            slot.save(update_fields=["remaining"])

class PartnerPublicProfileView(RetrieveAPIView):
    """Public partner profil görüntüleme - herkese açık"""
    serializer_class = PartnerPublicProfileSerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"
    lookup_url_kwarg = "slug"

    def get_queryset(self):
        return PartnerProfile.objects.select_related("user").all()

    def get_object(self):
        slug = self.kwargs.get(self.lookup_url_kwarg)
        return get_object_or_404(self.get_queryset(), slug=slug)

class FavoriteViewSet(viewsets.ModelViewSet):
    """Favoriler ViewSet"""
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user).select_related('listing', 'listing__owner').prefetch_related('listing__media')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

