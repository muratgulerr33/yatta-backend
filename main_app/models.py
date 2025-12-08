from django.db import models
from django.db.models import Q
from django.conf import settings
from django.utils.text import slugify
from core.utils.slug import unique_slugify

class Service(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.title

# Create your models here.

# Ortak zaman damgası
class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)  # ilk oluşturma
    updated_at = models.DateTimeField(auto_now=True)      # her kayıtta güncelle

    class Meta:
        abstract = True

# Basit seçimler
class ListingStatus(models.TextChoices):
    DRAFT = "draft", "Taslak"
    PUBLISHED = "published", "Yayında"
    ARCHIVED = "archived", "Arşiv"

class Currency(models.TextChoices):
    TRY = "TRY", "TL"
    USD = "USD", "USD"
    EUR = "EUR", "EUR"

# V1 Listing Enum'ları
class BoatType(models.TextChoices):
    MOTOR_YAT = "motor-yat", "Motor Yat"
    YELKENLI = "yelkenli", "Yelkenli"
    KATAMARAN = "katamaran", "Katamaran"
    SÜPER_YAT = "süper-yat", "Süper Yat"
    SPORTIF = "sportif", "Spor Tekne"
    DİĞER = "diğer", "Diğer"

class HullType(models.TextChoices):
    FİBERGLASS = "fiberglass", "Fiberglass"
    ALUMINYUM = "aluminyum", "Alüminyum"
    AHŞAP = "ahşap", "Ahşap"
    ÇELİK = "çelik", "Çelik"
    KOMPOZİT = "kompozit", "Kompozit"
    DİĞER = "diğer", "Diğer"

class LicenseType(models.TextChoices):
    ÖZEL = "özel", "Özel (Bireysel)"
    TİCARİ = "ticari", "Ticari"

class FuelType(models.TextChoices):
    BENZİN = "benzin", "Benzin"
    DİZEL = "dizel", "Dizel"
    ELEKTRİK = "elektrik", "Elektrik"
    HİBRİT = "hibrit", "Hibrit"
    DİĞER = "diğer", "Diğer"

class SellerType(models.TextChoices):
    OWNER = "owner", "Sahibinden"
    REALTOR = "realtor", "Emlakçıdan"
    BROKER = "broker", "Broker"
    OTHER = "other", "Diğer"

class RegistryCountry(models.TextChoices):
    TR = "TR", "Türkiye"
    US = "US", "Amerika Birleşik Devletleri"
    GB = "GB", "Birleşik Krallık"
    MT = "MT", "Malta"
    NL = "NL", "Hollanda"
    FR = "FR", "Fransa"
    IT = "IT", "İtalya"
    ES = "ES", "İspanya"
    GR = "GR", "Yunanistan"
    DİĞER = "diğer", "Diğer"

class Listing(TimeStampedModel):
    """Satılık deniz aracı ilanı"""
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="listings")
    title = models.CharField(max_length=140)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, choices=Currency.choices, default=Currency.TRY)
    status = models.CharField(max_length=16, choices=ListingStatus.choices, default=ListingStatus.DRAFT)
    
    # V1 Sistem Alanları
    category_key = models.CharField(max_length=50, default="satilik-tekneler", editable=False)
    category_label = models.CharField(max_length=100, default="Satılık tekneler")
    country_code = models.CharField(max_length=2, default="TR")
    price_on_request = models.BooleanField(default=False)
    
    # V1 Domain Alanları - Tür ve Konum
    boat_type = models.CharField(max_length=32, choices=BoatType.choices, blank=True)
    location_province = models.CharField(max_length=100, blank=True)
    location_district = models.CharField(max_length=100, blank=True)
    
    # V1 Domain Alanları - Tekne Kimlik
    year_built = models.PositiveIntegerField(null=True, blank=True)
    brand_name = models.CharField(max_length=100, blank=True)
    model_name = models.CharField(max_length=100, blank=True)
    country_of_registry = models.CharField(max_length=10, choices=RegistryCountry.choices, default=RegistryCountry.TR)
    
    # V1 Domain Alanları - Boyut & Kapasite
    length_m = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    beam_m = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    capacity_people = models.PositiveIntegerField(null=True, blank=True)
    cabin_count = models.PositiveIntegerField(null=True, blank=True)
    
    # V1 Domain Alanları - Gövde & Ruhsat / Kullanım
    hull_type = models.CharField(max_length=32, choices=HullType.choices, blank=True)
    license_type = models.CharField(max_length=32, choices=LicenseType.choices, blank=True)
    
    # V1 Domain Alanları - Motor
    engine_count = models.PositiveIntegerField(null=True, blank=True)
    fuel_type = models.CharField(max_length=32, choices=FuelType.choices, blank=True)
    engine_info_note = models.TextField(blank=True, null=True)
    
    # V1 Domain Alanları - Satıcı Bilgileri
    seller_type = models.CharField(max_length=32, choices=SellerType.choices, blank=True)
    contact_phone = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["boat_type"]),
            models.Index(fields=["location_province"]),
            models.Index(fields=["price_on_request"]),
            models.Index(fields=["status"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title, slug_field_name="slug")
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.title


class ListingMedia(TimeStampedModel):
    """Listing için medya (fotoğraf) dosyaları"""
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="media")
    image = models.ImageField(upload_to="listings/%Y/%m/")
    is_cover = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Listing Media"
        verbose_name_plural = "Listing Media"
        ordering = ["order", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["listing"],
                condition=Q(is_cover=True),
                name="unique_cover_per_listing",
            ),
        ]

    def __str__(self):
        return f"{self.listing.title} - Media #{self.id}"

class BookingProduct(TimeStampedModel):
    """Rezervasyon yapılabilen ürün (tur/aktivite)"""
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="booking_products")
    title = models.CharField(max_length=140)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField(blank=True)
    base_price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, choices=Currency.choices, default=Currency.TRY)
    status = models.CharField(max_length=16, choices=ListingStatus.choices, default=ListingStatus.DRAFT)
    capacity = models.PositiveIntegerField(default=1)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:150]
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.title

class BookingSlot(TimeStampedModel):
    """Ürün için takvim/slot"""
    product = models.ForeignKey(BookingProduct, on_delete=models.CASCADE, related_name="slots")
    start = models.DateTimeField()
    end = models.DateTimeField()
    capacity = models.PositiveIntegerField(default=1)
    remaining = models.PositiveIntegerField(default=1)
    price_override = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["start"]

    def __str__(self) -> str:
        return f"{self.product.title} @ {self.start}"

class OrderStatus(models.TextChoices):
    PENDING = "pending", "Bekliyor"
    CONFIRMED = "confirmed", "Onaylandı"
    CANCELLED = "cancelled", "İptal"
    REFUNDED = "refunded", "İade"

class BookingOrder(TimeStampedModel):
    """Rezervasyon/satın alma kaydı"""
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="booking_orders")
    product = models.ForeignKey(BookingProduct, on_delete=models.PROTECT, related_name="orders")
    slot = models.ForeignKey(BookingSlot, on_delete=models.PROTECT, related_name="orders", null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, choices=Currency.choices, default=Currency.TRY)
    status = models.CharField(max_length=16, choices=OrderStatus.choices, default=OrderStatus.PENDING)

    def __str__(self) -> str:
        return f"Order#{self.id} - {self.buyer} - {self.product}"


class PartnerProfile(TimeStampedModel):
    """Partner olan kullanıcının işletme profili"""
    # Partner olan kullanıcının user kaydı
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="partner_profile",
    )
    business_name = models.CharField(max_length=255)  # işletme adı
    slug = models.SlugField(max_length=255, unique=True)  # herkese açık profil URL'i için
    city = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    address = models.TextField(blank=True)
    sector = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    description = models.TextField(blank=True)
    profile_image = models.CharField(max_length=255, blank=True)  # şimdilik basit string/URL

    def save(self, *args, **kwargs):
        # Slug yoksa veya boşsa business_name'den üret
        if (not self.slug or self.slug.strip() == "") and self.business_name:
            unique_slugify(self, self.business_name, slug_field_name="slug")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.business_name} ({self.user})"


class MemberProfile(TimeStampedModel):
    """Member rolündeki kullanıcının profil bilgileri"""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="member_profile",
    )
    phone = models.CharField(max_length=32, blank=True)
    city = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    address = models.TextField(blank=True)
    profile_image = models.ImageField(
        upload_to="customers/profile_images/",
        blank=True,
        null=True
    )

    class Meta:
        verbose_name = "Member Profil"
        verbose_name_plural = "Member Profiller"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.email} - MemberProfile"


class Favorite(TimeStampedModel):
    """Kullanıcı favorileri"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorites"
    )
    listing = models.ForeignKey(
        'Listing',
        on_delete=models.CASCADE,
        related_name="favorited_by"
    )

    class Meta:
        verbose_name = "Favori"
        verbose_name_plural = "Favoriler"
        unique_together = [['user', 'listing']]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.email} - {self.listing.title}"


# ============================================================================
# YENİ BOOKING MODELLERİ İÇİN CHOICES SINIFLARI
# ============================================================================

class TimeModelChoices(models.TextChoices):
    HOURLY = "hourly", "Saatlik"
    DAILY = "daily", "Günlük"
    NIGHTLY = "nightly", "Gecelik"
    FLEXIBLE = "flexible", "Esnek"


class CapacityModeChoices(models.TextChoices):
    FIXED = "fixed", "Sabit"
    VARIABLE = "variable", "Değişken"


class ProductStatusChoices(models.TextChoices):
    DRAFT = "draft", "Taslak"
    ACTIVE = "active", "Aktif"
    INACTIVE = "inactive", "Pasif"
    ARCHIVED = "archived", "Arşiv"


class ResourceStatusChoices(models.TextChoices):
    AVAILABLE = "available", "Müsait"
    UNAVAILABLE = "unavailable", "Müsait Değil"
    MAINTENANCE = "maintenance", "Bakımda"


class SlotStatusChoices(models.TextChoices):
    AVAILABLE = "available", "Müsait"
    BOOKED = "booked", "Rezerve"
    BLOCKED = "blocked", "Bloke"
    CANCELLED = "cancelled", "İptal"


class BookingStatusChoices(models.TextChoices):
    PENDING = "pending", "Bekliyor"
    CONFIRMED = "confirmed", "Onaylandı"
    CANCELLED = "cancelled", "İptal"
    COMPLETED = "completed", "Tamamlandı"
    REFUNDED = "refunded", "İade"


class PriceRuleTypeChoices(models.TextChoices):
    FIXED = "fixed", "Sabit"
    PERCENTAGE = "percentage", "Yüzde"
    DISCOUNT = "discount", "İndirim"


class CancellationFeeTypeChoices(models.TextChoices):
    FIXED = "fixed", "Sabit"
    PERCENTAGE = "percentage", "Yüzde"


class BookingSourceChoices(models.TextChoices):
    WEB = "web", "Web"
    MOBILE = "mobile", "Mobil"
    API = "api", "API"
    ADMIN = "admin", "Admin"


# ============================================================================
# YENİ BOOKING MODELLERİ
# ============================================================================

class ProductCategory(TimeStampedModel):
    """Ürün kategorisi"""
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Ürün Kategorisi"
        verbose_name_plural = "Ürün Kategorileri"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name


class ProductType(TimeStampedModel):
    """Ürün tipi"""
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.PROTECT,
        related_name="product_types"
    )
    code = models.CharField(max_length=50)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Ürün Tipi"
        verbose_name_plural = "Ürün Tipleri"
        constraints = [
            models.UniqueConstraint(
                fields=["category", "code"],
                name="unique_product_type_category_code"
            )
        ]
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.category.name} - {self.name}"


class Policy(TimeStampedModel):
    """İptal ve ödeme politikası"""
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    free_cancel_until_hours = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Kaç saat öncesine kadar ücretsiz iptal"
    )
    cancellation_fee_type = models.CharField(
        max_length=20,
        choices=CancellationFeeTypeChoices.choices,
        default=CancellationFeeTypeChoices.PERCENTAGE
    )
    cancellation_fee_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )
    payment_required_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=100.00,
        help_text="Rezervasyon sırasında ödenmesi gereken yüzde"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Politika"
        verbose_name_plural = "Politikalar"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(TimeStampedModel):
    """Rezervasyon yapılabilen ürün"""
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.PROTECT,
        related_name="products"
    )
    product_type = models.ForeignKey(
        ProductType,
        on_delete=models.PROTECT,
        related_name="products"
    )
    owner = models.ForeignKey(
        PartnerProfile,
        on_delete=models.PROTECT,
        related_name="products"
    )
    policy = models.ForeignKey(
        Policy,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products"
    )
    slug = models.SlugField(max_length=255, unique=True)
    title = models.CharField(max_length=255)
    subtitle = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    time_model = models.CharField(
        max_length=20,
        choices=TimeModelChoices.choices,
        default=TimeModelChoices.FLEXIBLE
    )
    base_price = models.DecimalField(max_digits=12, decimal_places=2)
    price_unit = models.CharField(
        max_length=20,
        help_text="per_person, per_unit, per_night, per_hour vb."
    )
    currency = models.CharField(
        max_length=3,
        choices=Currency.choices,
        default=Currency.TRY
    )
    capacity_units = models.PositiveIntegerField(
        default=1,
        help_text="Toplam birim sayısı (oda, tekne, araç vb.)"
    )
    capacity_persons = models.PositiveIntegerField(
        default=1,
        help_text="Birim başına kişi kapasitesi"
    )
    capacity_mode = models.CharField(
        max_length=20,
        choices=CapacityModeChoices.choices,
        default=CapacityModeChoices.FIXED
    )
    location_country = models.CharField(max_length=100, blank=True)
    location_city = models.CharField(max_length=100, blank=True)
    location_district = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )
    checkin_time = models.TimeField(
        null=True,
        blank=True,
        help_text="Konaklama için check-in saati (NIGHTLY ürünler için)"
    )
    checkout_time = models.TimeField(
        null=True,
        blank=True,
        help_text="Konaklama için check-out saati (NIGHTLY ürünler için)"
    )
    specifications = models.JSONField(
        default=dict,
        blank=True,
        help_text="Ek özellikler (JSON formatında)"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Ürün"
        verbose_name_plural = "Ürünler"
        indexes = [
            models.Index(fields=["category"]),
            models.Index(fields=["product_type"]),
            models.Index(fields=["owner"]),
            models.Index(fields=["location_city", "location_district"]),
            models.Index(fields=["slug"]),
        ]
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:250]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Resource(TimeStampedModel):
    """Ürün için kaynak (oda, tekne, araç vb.)"""
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="resources"
    )
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50)
    capacity_persons = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=20,
        choices=ResourceStatusChoices.choices,
        default=ResourceStatusChoices.AVAILABLE
    )
    attributes = models.JSONField(
        default=dict,
        blank=True,
        help_text="Ek özellikler (JSON formatında)"
    )

    class Meta:
        verbose_name = "Kaynak"
        verbose_name_plural = "Kaynaklar"
        constraints = [
            models.UniqueConstraint(
                fields=["product", "code"],
                name="unique_resource_product_code"
            )
        ]
        indexes = [
            models.Index(fields=["product"]),
        ]
        ordering = ["product", "name"]

    def __str__(self):
        return f"{self.product.title} - {self.name}"


class AvailabilitySlot(TimeStampedModel):
    """Müsaitlik slotu"""
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="availability_slots"
    )
    resource = models.ForeignKey(
        Resource,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="availability_slots"
    )
    time_model = models.CharField(
        max_length=20,
        choices=TimeModelChoices.choices
    )
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    capacity_units = models.PositiveIntegerField(default=1)
    available_units = models.PositiveIntegerField(default=1)
    price_override = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    price_unit_override = models.CharField(
        max_length=20,
        blank=True,
        help_text="Bu slot için özel fiyat birimi"
    )
    status = models.CharField(
        max_length=20,
        choices=SlotStatusChoices.choices,
        default=SlotStatusChoices.AVAILABLE
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Ek bilgiler (JSON formatında)"
    )

    class Meta:
        verbose_name = "Müsaitlik Slotu"
        verbose_name_plural = "Müsaitlik Slotları"
        indexes = [
            models.Index(fields=["resource", "start_datetime"]),
            models.Index(fields=["product", "start_datetime"]),
            models.Index(
                fields=["status"],
                condition=models.Q(status=SlotStatusChoices.AVAILABLE),
                name="available_slots_idx"
            ),
        ]
        ordering = ["start_datetime"]

    def __str__(self):
        return f"{self.product.title} @ {self.start_datetime}"


class PriceRule(TimeStampedModel):
    """Fiyat kuralı"""
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="price_rules"
    )
    name = models.CharField(max_length=255)
    rule_type = models.CharField(
        max_length=20,
        choices=PriceRuleTypeChoices.choices,
        default=PriceRuleTypeChoices.FIXED
    )
    date_from = models.DateField(null=True, blank=True)
    date_to = models.DateField(null=True, blank=True)
    days_of_week = models.JSONField(
        default=list,
        blank=True,
        help_text="Haftanın günleri [0=Pazartesi, 6=Pazar]"
    )
    min_duration = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Minimum süre (saat/gün/gece)"
    )
    max_duration = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Maksimum süre (saat/gün/gece)"
    )
    min_persons = models.PositiveIntegerField(null=True, blank=True)
    max_persons = models.PositiveIntegerField(null=True, blank=True)
    adjustment_type = models.CharField(
        max_length=20,
        choices=PriceRuleTypeChoices.choices,
        default=PriceRuleTypeChoices.FIXED
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Fiyat Kuralı"
        verbose_name_plural = "Fiyat Kuralları"
        ordering = ["product", "-created_at"]

    def __str__(self):
        return f"{self.product.title} - {self.name}"


class Customer(TimeStampedModel):
    """Müşteri"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="customers"
    )
    full_name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=50, blank=True)
    country = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Ek bilgiler (JSON formatında)"
    )

    class Meta:
        verbose_name = "Müşteri"
        verbose_name_plural = "Müşteriler"
        ordering = ["-created_at"]

    def __str__(self):
        return self.full_name


class Addon(TimeStampedModel):
    """Ürün ek hizmeti"""
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="addons"
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    price_unit = models.CharField(
        max_length=20,
        help_text="per_person, per_booking, per_night vb."
    )
    is_required = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Ek Hizmet"
        verbose_name_plural = "Ek Hizmetler"
        ordering = ["product", "name"]

    def __str__(self):
        return f"{self.product.title} - {self.name}"


class Booking(TimeStampedModel):
    """Rezervasyon"""
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="bookings"
    )
    resource = models.ForeignKey(
        Resource,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="bookings"
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="bookings"
    )
    policy = models.ForeignKey(
        Policy,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bookings"
    )
    time_model = models.CharField(
        max_length=20,
        choices=TimeModelChoices.choices
    )
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    persons = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(
        max_length=3,
        choices=Currency.choices,
        default=Currency.TRY
    )
    status = models.CharField(
        max_length=20,
        choices=BookingStatusChoices.choices,
        default=BookingStatusChoices.PENDING
    )
    source = models.CharField(
        max_length=20,
        choices=BookingSourceChoices.choices,
        default=BookingSourceChoices.WEB
    )
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name = "Rezervasyon"
        verbose_name_plural = "Rezervasyonlar"
        indexes = [
            models.Index(fields=["resource"]),
            models.Index(fields=["product"]),
            models.Index(fields=["customer"]),
            models.Index(fields=["status", "created_at"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"Booking#{self.id} - {self.product.title} - {self.customer.full_name}"


class BookingAddon(TimeStampedModel):
    """Rezervasyon ek hizmeti"""
    booking = models.ForeignKey(
        Booking,
        on_delete=models.PROTECT,
        related_name="addons"
    )
    addon = models.ForeignKey(
        Addon,
        on_delete=models.PROTECT,
        related_name="booking_addons"
    )
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = "Rezervasyon Ek Hizmeti"
        verbose_name_plural = "Rezervasyon Ek Hizmetleri"
        ordering = ["booking", "addon"]

    def __str__(self):
        return f"{self.booking} - {self.addon.name}"
