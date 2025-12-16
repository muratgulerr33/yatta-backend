# main_app/serializers.py
from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Listing, ListingMedia, BookingProduct, BookingSlot, BookingOrder, ListingStatus, PartnerProfile, Favorite

User = get_user_model()

class UserPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email"]
        read_only_fields = fields

class ListingMediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingMedia
        fields = ["id", "listing", "image", "is_cover", "order", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]
    
    def validate(self, attrs):
        """Aynı listing için birden fazla is_cover=True medya oluşturulmasını engelle"""
        is_cover = attrs.get("is_cover", False)
        listing = attrs.get("listing")
        
        # Eğer instance varsa ve listing attrs'da yoksa, instance'dan al
        if not listing and self.instance:
            listing = self.instance.listing
        
        if is_cover and listing:
            # Mevcut is_cover=True kayıtları kontrol et
            existing_cover = ListingMedia.objects.filter(
                listing=listing,
                is_cover=True
            )
            # Update durumunda kendi kaydını hariç tut
            if self.instance:
                existing_cover = existing_cover.exclude(pk=self.instance.pk)
            
            if existing_cover.exists():
                raise serializers.ValidationError({
                    "is_cover": "Bu ilan için zaten bir kapak fotoğrafı mevcut. "
                               "Önce mevcut kapak fotoğrafını kaldırın veya güncelleyin."
                })
        
        return attrs

class ListingSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source="owner.username")
    owner_id = serializers.ReadOnlyField(source="owner.id")
    media = ListingMediaSerializer(many=True, read_only=True)
    engine_info_note = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
    )
    
    class Meta:
        model = Listing
        fields = [
            "id", "owner", "owner_id", "title", "slug", "description",
            "price", "currency", "status", "created_at", "updated_at",
            # V1 Sistem Alanları
            "category_key", "category_label", "country_code", "price_on_request",
            # V1 Domain Alanları - Tür ve Konum
            "boat_type", "location_province", "location_district",
            # V1 Domain Alanları - Tekne Kimlik
            "year_built", "brand_name", "country_of_registry",
            # V1 Domain Alanları - Boyut & Kapasite
            "length_m", "beam_m", "capacity_people", "cabin_count",
            # V1 Domain Alanları - Gövde & Ruhsat / Kullanım
            "hull_type", "license_type",
            # V1 Domain Alanları - Motor
            "engine_count", "fuel_type", "engine_info_note",
            # V1 Domain Alanları - Satıcı Bilgileri
            "seller_type", "contact_phone",
            # Media
            "media",
        ]
        read_only_fields = ["id", "owner", "owner_id", "slug", "created_at", "updated_at", "media"]
    
    def validate(self, attrs):
        """V1 zorunlu alan validasyonları"""
        # V1 zorunlu alanlar listesi
        required_fields = {
            "boat_type": "Tekne türü",
            "location_province": "İl",
            "location_district": "İlçe",
            "year_built": "İnşa yılı",
            "brand_name": "Marka adı",
            "length_m": "Uzunluk (metre)",
            "capacity_people": "Kişi kapasitesi",
            "cabin_count": "Kabin sayısı",
            "hull_type": "Gövde tipi",
            "license_type": "Ruhsat tipi",
            "engine_count": "Motor sayısı",
            "fuel_type": "Yakıt tipi",
            "seller_type": "Satıcı tipi",
            "contact_phone": "İletişim telefonu",
        }
        
        # Eksik alanları kontrol et
        missing_fields = []
        for field, label in required_fields.items():
            value = attrs.get(field)
            # instance varsa ve attrs'da yoksa instance'dan al
            if value is None and self.instance:
                value = getattr(self.instance, field, None)
            # Boş string, None veya boş değer kontrolü
            if not value and value != 0:
                missing_fields.append(label)
        
        if missing_fields:
            raise serializers.ValidationError({
                "required_fields": f"Şu alanlar zorunludur: {', '.join(missing_fields)}"
            })
        
        # price_on_request mantığı
        price_on_request = attrs.get("price_on_request")
        if price_on_request is None and self.instance:
            price_on_request = self.instance.price_on_request
        
        price = attrs.get("price")
        if price is None and self.instance:
            price = self.instance.price
        
        if price_on_request is False:
            if price is None:
                raise serializers.ValidationError({
                    "price": "Fiyat bilgisi zorunludur (price_on_request=False olduğunda)."
                })
        
        return attrs

class BookingProductSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source="owner.username")
    class Meta:
        model = BookingProduct
        fields = [
            "id", "owner", "title", "slug", "description",
            "base_price", "currency", "status", "capacity",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "owner", "slug", "created_at", "updated_at"]

class BookingSlotSerializer(serializers.ModelSerializer):
    product_title = serializers.ReadOnlyField(source="product.title")
    class Meta:
        model = BookingSlot
        fields = [
            "id", "product", "product_title", "start", "end",
            "capacity", "remaining", "price_override", "is_active",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "product_title", "created_at", "updated_at"]

    def validate(self, attrs):
        # Sadece ürün sahibinin slot oluşturmasına/düzenlemesine izin ver
        request = self.context.get("request")
        if request and request.user and request.user.is_authenticated and request.method in ("POST", "PUT", "PATCH"):
            product = attrs.get("product") or getattr(self.instance, "product", None)
            if product and product.owner_id != request.user.id:
                raise serializers.ValidationError("Bu ürün size ait değil; slot oluşturamaz/güncelleyemezsiniz.")
        return attrs

class BookingOrderSerializer(serializers.ModelSerializer):
    buyer = serializers.ReadOnlyField(source="buyer.username")
    product_title = serializers.ReadOnlyField(source="product.title")
    slot_id = serializers.PrimaryKeyRelatedField(source="slot", queryset=BookingSlot.objects.all(), required=False, allow_null=True)

    class Meta:
        model = BookingOrder
        fields = [
            "id", "buyer", "product", "product_title", "slot_id",
            "amount", "currency", "status", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "buyer", "product_title", "status", "created_at", "updated_at"]

    def validate(self, attrs):
        # Basit doğrulamalar
        product = attrs.get("product") or getattr(self.instance, "product", None)
        slot = attrs.get("slot") or getattr(self.instance, "slot", None)
        if slot and slot.product_id != getattr(product, "id", None):
            raise serializers.ValidationError("Slot seçimi ürünle eşleşmiyor.")
        return attrs

class PartnerPublicProfileSerializer(serializers.ModelSerializer):
    """Public partner profil serializer - herkese açık bilgiler"""
    class Meta:
        model = PartnerProfile
        fields = [
            "slug",
            "business_name",
            "description",
            "city",
            "district",
            "address",
            "sector",
            "phone",
            "email",
            "profile_image",
        ]
        read_only_fields = fields

class FavoriteSerializer(serializers.ModelSerializer):
    """Favori serializer - listing bilgileriyle birlikte"""
    listing = ListingSerializer(read_only=True)
    listing_id = serializers.PrimaryKeyRelatedField(
        queryset=Listing.objects.filter(status=ListingStatus.PUBLISHED),
        source='listing',
        write_only=True
    )

    class Meta:
        model = Favorite
        fields = ["id", "listing", "listing_id", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        """Aynı listing'in tekrar favoriye eklenmesini engelle"""
        request = self.context.get("request")
        listing = attrs.get("listing")
        
        if request and request.user.is_authenticated and listing:
            existing = Favorite.objects.filter(user=request.user, listing=listing)
            if self.instance:
                existing = existing.exclude(pk=self.instance.pk)
            if existing.exists():
                raise serializers.ValidationError({
                    "listing": "Bu ilan zaten favorilerinizde."
                })
        
        return attrs

