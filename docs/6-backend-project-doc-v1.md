# YATTA — Proje Dokümantasyonu (kanonik): Backend

> **Güncelleme tarihi:** 07 Kasım 2025 (UTC+3)  
> **Kapsam:** Üretim mimarisi, komutlar, servisler, CI/CD, güvenlik, tema kararı ve kısa yol haritası.  
> **Sürümler:** **Node 20**, **Python 3.12**, **Django 5.2.7**, **Next.js 15 (React 19)**, **Nginx**, **Let's Encrypt**.

---

## 1) Mimari Özeti (Üretim)
- **Sunucu:** Kamatera Cloud — Ubuntu 24.04 — IP: **185.247.118.58**
- **Frontend (SSR):** Next.js 15 — **Domain:** `yatta.com.tr` → **127.0.0.1:3000`** — **Servis:** `yatta-next.service`
- **Backend (API):** Django 5.2.7 (Gunicorn) — **Domain:** `api.yatta.com.tr` → **127.0.0.1:8000`** — **Servis:** `yatta-backend.service`
- **SSL:** Let's Encrypt (otomatik yenileme)  
- **CI/CD:** GitHub push → Flask Webhook → `webhook.sh` → `git pull` → `npm ci` → `npm run build` → `systemctl restart yatta-next`
- **Dizinler:**
  - Frontend: `/home/yatta/apps/frontend`
  - Backend: `/home/yatta/apps/backend`

---

## 2) Tema Kararı (V1)
- **V1:** **Sadece Light** (karar **kilitli**).  
- **V1.1:** **Dark** tema **backlog**'da.  
- **Gerekçe kısa:** Test yükü ↓, okunabilirlik ↑, CSS kapsamı ↓, CI/CD hızlanır.

> **Not:** Tüm tasarım/renk doğrulamalarında şimdilik **Light** dikkate alınacaktır.

---

## 3) Frontend — Next.js 15 (SSR)
**Build (CI/CD ve lokal prod test):**
```bash
# Amaç: Üretim build'i
cd /home/yatta/apps/frontend
npm ci && npm run build                 # build
npm run start -- -p 3000                # lokal prod başlat (test için)
```
**Servis (systemd):**
```bash
# Amaç: Üretim servis yönetimi
sudo systemctl status yatta-next
sudo systemctl restart yatta-next
journalctl -u yatta-next -n 100 --no-pager
```
**Nginx:** `yatta.com.tr` → `127.0.0.1:3000` (proxy).  
**SEO & Middleware:** `robots.txt`, `sitemap.xml`, **canonical** link, güvenlik başlıkları aktiftir.  
**Sağlık kontrolü (hızlı):**
```bash
curl -I https://yatta.com.tr/
CSS_URL=$(curl -s https://yatta.com.tr/yakindayiz | grep -oE '/_next/static/[^\"]+\.css' | head -1)
echo $CSS_URL && curl -I -L https://yatta.com.tr$CSS_URL | sed -n '1,8p'
```

> **Not (build standardı):** Üretimde **standart build + `npm run start`** kullanılır. Ek kopyalama adımlarına gerek yoktur.

---

## 4) Backend — Django 5.2.7 (Gunicorn)
**Temel komutlar:**
```bash
cd /home/yatta/apps/backend
source .venv/bin/activate
python manage.py migrate && python manage.py collectstatic --noinput
```
**Servis (systemd):**
```bash
sudo systemctl status yatta-backend
sudo systemctl restart yatta-backend
journalctl -u yatta-backend -n 100 --no-pager
```
**Sağlık ucu:**
```bash
curl -s https://api.yatta.com.tr/health/ping
# Beklenen: {"status":"healthy"}
```
**CORS/JWT Notu:** V1'de **JWT + HttpOnly cookie** hedeflenmektedir (aşağıda Yol Haritası).

---

## 5) CI/CD — Webhook Akışı
**Akış:** GitHub push → Flask Webhook → `/home/yatta/apps/frontend/webhook.sh`  
**Örnek `webhook.sh` (özet):**
```bash
#!/bin/bash
cd /home/yatta/apps/frontend

echo "=== GÜNCELLEME BAŞLADI ==="
git pull origin main

echo "=== BUILD BAŞLADI ==="
npm ci && npm run build

echo "=== SERVİS YENİDEN BAŞLATILIYOR ==="
sudo systemctl restart yatta-next

echo "=== TAMAM ==="
```
> **Not:** Dosya yürütülebilir olmalı: `chmod +x /home/yatta/apps/frontend/webhook.sh`

---

## 6) Güvenlik & SEO
- **SSL:** Let's Encrypt (otomatik yenileme).  
- **Güvenlik başlıkları:** `Strict-Transport-Security`, `X-Frame-Options`, `Referrer-Policy`, `X-XSS-Protection` aktiftir.  
- **SEO:** `robots.txt`, `sitemap.xml`, **canonical** ve TR→ASCII **slug normalize** middleware devrede.

---

## 7) Renkler & UI (Light)
- **Durum:** Light tema **aktif**.  
- **Son teyit:** `palette-preview.html` ile grid önizleme (arka plan: açık).  
- **Kaynak:** `app/globals.css` tokenlar güncel; okunabilirlik (kontrast) ≥ WCAG AA hedefi.

> **Dark** ile ilgili tüm işler V1.1'e ertelenmiştir.

---

## 8) RBAC V2 — Rol ve Yetkilendirme Sistemi (Kasım 2025)

> **Güncel durum (RBAC V2.1):** Seller rolü kaldırıldı, yeni kullanıcılar otomatik `member` rolüyle oluşturuluyor. Ayrıntılar için bkz. `12-backend-05-rbac-v2.1-member-default-v1.md`.

### ✅ Durum: Tamamlandı

**RBAC V2 Modeli:**
- **Roller:** `admin`, `partner`, `member`, `integration`
- **Gruplar:** `seller` (satılık ilan yetkisi)
- **V1 Rolleri:** `buyer`, `seller_booking`, `seller_listing` → taşındı ve silindi

### 🔐 Roller ve Gruplar

| Slug | Görünür Ad | Açıklama |
|------|------------|----------|
| `admin` | Yönetici | Tüm yetkilere sahip |
| `partner` | Partner | Rezervasyon/slot yönetimi |
| `member` | Üye | Rezervasyon yapabilen kullanıcı |
| `integration` | Servis Hesabı | API erişimi (UI yok) |

**Gruplar:**
- `seller`: Satılık ilan açma/düzenleme/silme yetkisi

### 📋 V1 → V2 Dönüşümü

| Eski Rol | Yeni Durum |
|----------|------------|
| `buyer` | → `member` (rol) |
| `seller_booking` | → `partner` (rol) |
| `seller_listing` | → `member` (rol) + `seller` (grup) |

### 🛠️ Komutlar

```bash
# RBAC V2 seed (roller + grup)
python3 manage.py seed_roles

# Eski rollerin taşınması/silinmesi
python3 manage.py cleanup_roles_v2

# Roller kontrol
python3 manage.py shell -c "from accounts.models import Role; print(sorted(Role.objects.values_list('slug', flat=True)))"

# Kullanıcı test
python3 manage.py shell -c "from django.contrib.auth import get_user_model; U=get_user_model(); u=U.objects.first(); print(u.username, getattr(getattr(getattr(u,'role_link',None),'role',None),'slug',None), list(u.groups.values_list('name', flat=True)))"
```

**Beklenen Çıktı:**
- Roller: `['admin', 'integration', 'member', 'partner']`
- Eski seller_listing kullanıcısı: `role=member`, `groups=['seller']`

### 🔒 Permission Sınıfları (DRF)

**Dosya:** `core/permissions.py`

```python
from rest_framework.permissions import IsAuthenticated

class IsPartner(IsAuthenticated):
    """Partner rolü kontrolü (eski seller_booking)"""
    def has_permission(self, request, view):
        return super().has_permission(request, view) and \
               getattr(getattr(request.user, "role_link", None), "role", None) and \
               request.user.role_link.role.slug == "partner"

class IsMember(IsAuthenticated):
    """Member rolü kontrolü (eski buyer)"""
    def has_permission(self, request, view):
        return super().has_permission(request, view) and \
               getattr(getattr(request.user, "role_link", None), "role", None) and \
               request.user.role_link.role.slug == "member"

class InSellerGroup(IsAuthenticated):
    """Seller grubu kontrolü (eski seller_listing)"""
    def has_permission(self, request, view):
        return super().has_permission(request, view) and \
               request.user.groups.filter(name="seller").exists()

class IsAdmin(IsAuthenticated):
    """Admin kontrolü (superuser veya staff)"""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return bool(getattr(request.user, "is_superuser", False) or getattr(request.user, "is_staff", False))
```

### 📦 Migration ve Seed

- **Migration:** `accounts/migrations/0002_rbac_v2.py` — V2 rolleri oluşturur, eski rolleri pasifleştirir
- **Seed Komutu:** `seed_roles.py` — V2 rolleri idempotent oluşturur
- **Cleanup Komutu:** `cleanup_roles_v2.py` — Eski rolleri taşıyıp siler

---

## 9) Domain Modeli — Listing ve Booking Modelleri (Kasım 2025)

### ✅ Durum: Tamamlandı

**Güncel 2025 durumu:** Listing ve Booking modelleri genişletildi, yeni enum'lar ve alanlar eklendi.

### 📋 Enum Sınıfları (TextChoices)

**Listing Enum'ları:**
- `ListingStatus`: `DRAFT`, `PUBLISHED`, `ARCHIVED`
- `Currency`: `TRY`, `USD`, `EUR`
- `BoatType`: `MOTOR_YAT`, `YELKENLI`, `KATAMARAN`, `SÜPER_YAT`, `SPORTIF`, `DİĞER`
- `HullType`: `FİBERGLASS`, `ALUMINYUM`, `AHŞAP`, `ÇELİK`, `KOMPOZİT`, `DİĞER`
- `LicenseType`: `ÖZEL`, `TİCARİ`
- `FuelType`: `BENZİN`, `DİZEL`, `ELEKTRİK`, `HİBRİT`, `DİĞER`
- `SellerType`: `SAHİBİNDEN`, `EMLAKÇIDAN`, `BROKER`, `DİĞER` (Güncel 2025: `SAHİBİ` → `SAHİBİNDEN` olarak güncellendi)
- `RegistryCountry`: `TR`, `US`, `GB`, `MT`, `NL`, `FR`, `IT`, `ES`, `GR`, `DİĞER`

> **Not (2025-11-30):** `UsageType` enum'u ve `Listing.usage_type` alanı kaldırıldı. Artık kullanılmamaktadır.

**Booking Enum'ları:**
- `TimeModelChoices`: `HOURLY`, `DAILY`, `NIGHTLY`, `FLEXIBLE`
- `CapacityModeChoices`: `FIXED`, `VARIABLE`
- `ProductStatusChoices`: `DRAFT`, `ACTIVE`, `INACTIVE`, `ARCHIVED`
- `ResourceStatusChoices`: `AVAILABLE`, `UNAVAILABLE`, `MAINTENANCE`
- `SlotStatusChoices`: `AVAILABLE`, `BOOKED`, `BLOCKED`, `CANCELLED`
- `BookingStatusChoices`: `PENDING`, `CONFIRMED`, `CANCELLED`, `COMPLETED`, `REFUNDED`
- `PriceRuleTypeChoices`: `FIXED`, `PERCENTAGE`, `DISCOUNT`
- `CancellationFeeTypeChoices`: `FIXED`, `PERCENTAGE`
- `BookingSourceChoices`: `WEB`, `MOBILE`, `API`, `ADMIN`

### 🏗️ Temel Modeller

**TimeStampedModel (Abstract):**
- `created_at`: DateTimeField (auto_now_add)
- `updated_at`: DateTimeField (auto_now)

**Service Model:**
- `title`: CharField(max_length=255)
- `description`: TextField
- `price`: DecimalField(max_digits=10, decimal_places=2)

### 📦 Listing Modeli (Genişletilmiş)

**V1 Sistem Alanları:**
- `category_key`: CharField (default: "satilik-tekneler")
- `category_label`: CharField (default: "Satılık tekneler")
- `country_code`: CharField (default: "TR")
- `price_on_request`: BooleanField (default: False)

**V1 Domain Alanları — Tür ve Konum:**
- `boat_type`: CharField (choices: BoatType)
- `location_province`: CharField
- `location_district`: CharField

**V1 Domain Alanları — Tekne Kimlik:**
- `year_built`: PositiveIntegerField
- `brand_name`: CharField
- `model_name`: CharField
- `country_of_registry`: CharField (choices: RegistryCountry)

**V1 Domain Alanları — Boyut & Kapasite:**
- `length_m`: DecimalField
- `beam_m`: DecimalField
- `capacity_people`: PositiveIntegerField
- `cabin_count`: PositiveIntegerField

**V1 Domain Alanları — Gövde & Ruhsat:**
- `hull_type`: CharField (choices: HullType)
- `license_type`: CharField (choices: LicenseType)

> **Not (2025-11-30):** `usage_type` alanı kaldırıldı.

**V1 Domain Alanları — Motor:**
- `engine_count`: PositiveIntegerField
- `fuel_type`: CharField (choices: FuelType)
- `engine_info_note`: TextField (null=True, blank=True) (Güncel 2025-12-01: Opsiyonel yapıldı, migration: `0010_alter_listing_engine_info_note.py`)

**V1 Domain Alanları — Satıcı Bilgileri:**
- `seller_type`: CharField (choices: SellerType)
- `contact_phone`: CharField

### 📸 ListingMedia Modeli

- `listing`: ForeignKey(Listing, related_name="media")
- `image`: ImageField(upload_to="listings/%Y/%m/")
- `is_cover`: BooleanField (default: False)
- `order`: PositiveIntegerField (default: 0)
- **Constraint:** Her listing için sadece bir `is_cover=True` medya olabilir

### 🎫 Booking Modelleri (V1)

**BookingProduct:**
- `owner`: ForeignKey(User, related_name="booking_products")
- `title`: CharField(max_length=140)
- `slug`: SlugField(max_length=160, unique=True)
- `description`: TextField
- `base_price`: DecimalField(max_digits=12, decimal_places=2)
- `currency`: CharField (choices: Currency)
- `status`: CharField (choices: ListingStatus)
- `capacity`: PositiveIntegerField (default: 1)

**BookingSlot:**
- `product`: ForeignKey(BookingProduct, related_name="slots")
- `start`: DateTimeField
- `end`: DateTimeField
- `capacity`: PositiveIntegerField (default: 1)
- `remaining`: PositiveIntegerField (default: 1)
- `price_override`: DecimalField (nullable)
- `is_active`: BooleanField (default: True)

**BookingOrder:**
- `buyer`: ForeignKey(User, related_name="booking_orders")
- `product`: ForeignKey(BookingProduct, related_name="orders")
- `slot`: ForeignKey(BookingSlot, related_name="orders", nullable)
- `amount`: DecimalField(max_digits=12, decimal_places=2)
- `currency`: CharField (choices: Currency)
- `status`: CharField (choices: OrderStatus)

**OrderStatus Enum:**
- `PENDING`: Bekliyor
- `CONFIRMED`: Onaylandı
- `CANCELLED`: İptal
- `REFUNDED`: İade

### 🏢 Profil Modelleri

**PartnerProfile:**
- `user`: OneToOneField(User, related_name="partner_profile")
- `business_name`: CharField(max_length=255)
- `slug`: SlugField(max_length=255, unique=True)
- `city`, `district`, `address`: CharField/TextField
- `sector`: CharField
- `phone`, `email`: CharField/EmailField
- `description`: TextField
- `profile_image`: CharField (URL string)

**MemberProfile:**
- `user`: OneToOneField(User, related_name="member_profile")
- `phone`: CharField
- `city`, `district`, `address`: CharField/TextField
- `profile_image`: ImageField(upload_to="customers/profile_images/")

### 🎯 Yeni Booking Modelleri (Genişletilmiş)

**ProductCategory:**
- `code`: CharField(max_length=50, unique=True)
- `name`: CharField(max_length=255)
- `description`: TextField
- `is_active`: BooleanField
- `sort_order`: PositiveIntegerField

**ProductType:**
- `category`: ForeignKey(ProductCategory)
- `code`: CharField(max_length=50)
- `name`: CharField(max_length=255)
- `description`: TextField
- `is_active`: BooleanField

**Policy:**
- `name`: CharField(max_length=255)
- `description`: TextField
- `free_cancel_until_hours`: PositiveIntegerField (nullable)
- `cancellation_fee_type`: CharField (choices: CancellationFeeTypeChoices)
- `cancellation_fee_value`: DecimalField (nullable)
- `payment_required_percent`: DecimalField (default: 100.00)
- `is_active`: BooleanField

**Product (Genişletilmiş):**
- `category`: ForeignKey(ProductCategory)
- `product_type`: ForeignKey(ProductType)
- `owner`: ForeignKey(PartnerProfile, related_name="products")
- `policy`: ForeignKey(Policy, nullable)
- `slug`: SlugField(max_length=255, unique=True)
- `title`: CharField(max_length=255)
- `subtitle`: CharField(max_length=255)
- `description`: TextField
- `time_model`: CharField (choices: TimeModelChoices)
- `base_price`: DecimalField(max_digits=12, decimal_places=2)
- `price_unit`: CharField (örn: "per_person", "per_unit", "per_night", "per_hour")
- `currency`: CharField (choices: Currency)
- `capacity_units`: PositiveIntegerField
- `capacity_persons`: PositiveIntegerField
- `capacity_mode`: CharField (choices: CapacityModeChoices)
- `location_country`, `location_city`, `location_district`: CharField
- `latitude`, `longitude`: DecimalField (nullable)
- `checkin_time`, `checkout_time`: TimeField (nullable)
- `specifications`: JSONField
- `is_active`: BooleanField

**Resource:**
- `product`: ForeignKey(Product, related_name="resources")
- `name`: CharField(max_length=255)
- `code`: CharField(max_length=50)
- `capacity_persons`: PositiveIntegerField
- `status`: CharField (choices: ResourceStatusChoices)
- `attributes`: JSONField

**AvailabilitySlot:**
- `product`: ForeignKey(Product, related_name="availability_slots")
- `resource`: ForeignKey(Resource, nullable)
- `time_model`: CharField (choices: TimeModelChoices)
- `start_datetime`: DateTimeField
- `end_datetime`: DateTimeField
- `capacity_units`: PositiveIntegerField
- `available_units`: PositiveIntegerField
- `price_override`: DecimalField (nullable)
- `price_unit_override`: CharField
- `status`: CharField (choices: SlotStatusChoices)
- `metadata`: JSONField

**PriceRule:**
- `product`: ForeignKey(Product, related_name="price_rules")
- `name`: CharField(max_length=255)
- `rule_type`: CharField (choices: PriceRuleTypeChoices)
- `date_from`, `date_to`: DateField (nullable)
- `days_of_week`: JSONField (list)
- `min_duration`, `max_duration`: PositiveIntegerField (nullable)
- `min_persons`, `max_persons`: PositiveIntegerField (nullable)
- `adjustment_type`: CharField (choices: PriceRuleTypeChoices)
- `amount`: DecimalField(max_digits=12, decimal_places=2)
- `is_active`: BooleanField

**Customer:**
- `user`: ForeignKey(User, nullable, related_name="customers")
- `full_name`: CharField(max_length=255)
- `email`: EmailField
- `phone`: CharField
- `country`, `city`: CharField
- `metadata`: JSONField

**Addon:**
- `product`: ForeignKey(Product, related_name="addons")
- `name`: CharField(max_length=255)
- `description`: TextField
- `price`: DecimalField(max_digits=12, decimal_places=2)
- `price_unit`: CharField
- `is_required`: BooleanField
- `is_active`: BooleanField

**Booking (Genişletilmiş):**
- `product`: ForeignKey(Product, related_name="bookings")
- `resource`: ForeignKey(Resource, nullable, related_name="bookings")
- `customer`: ForeignKey(Customer, related_name="bookings")
- `policy`: ForeignKey(Policy, nullable, related_name="bookings")
- `time_model`: CharField (choices: TimeModelChoices)
- `start_datetime`: DateTimeField
- `end_datetime`: DateTimeField
- `persons`: PositiveIntegerField
- `unit_price`: DecimalField(max_digits=12, decimal_places=2)
- `total_price`: DecimalField(max_digits=12, decimal_places=2)
- `currency`: CharField (choices: Currency)
- `status`: CharField (choices: BookingStatusChoices)
- `source`: CharField (choices: BookingSourceChoices)
- `notes`: TextField

**BookingAddon:**
- `booking`: ForeignKey(Booking, related_name="addons")
- `addon`: ForeignKey(Addon, related_name="booking_addons")
- `quantity`: PositiveIntegerField
- `unit_price`: DecimalField(max_digits=12, decimal_places=2)
- `total_price`: DecimalField(max_digits=12, decimal_places=2)

### 🔌 API ViewSet'ler

**Dosya:** `main_app/views_api.py`

**ListingViewSet:**
- **Actions:** `list`, `retrieve`, `create`, `update`, `destroy`, `mine` (custom)
- **Permissions (Güncel 2025-12-03 - RBAC V2.1):** 
  - `list`, `retrieve`: `AllowAny`
  - Mutasyonlar: `IsAuthenticated()` (artık tüm login kullanıcılar için açık)
  - `mine` action: `IsAuthenticated()` (önceden: `IsAuthenticated() + IsSellerListing()`)
- **Filtreleme:** `boat_type`, `location_province`, `price_on_request`, `min_price`, `max_price`, `year_built_min`, `year_built_max`
- **Queryset:** Public listelerde sadece `status=PUBLISHED` gösterilir
- **Güvenlik:** Owner filtreleri korundu - kullanıcılar sadece kendi ilanlarını güncelleyip silebilir

**ListingMediaViewSet:**
- **Actions:** `list`, `retrieve`, `create`, `update`, `destroy`
- **Permissions (Güncel 2025-12-03 - RBAC V2.1):**
  - `list`, `retrieve`: `AllowAny`
  - Mutasyonlar: `IsAuthenticated()` (artık tüm login kullanıcılar için açık)
- **Özellikler:** 
  - `is_cover` kontrolü (her listing için tek kapak fotoğrafı)
  - `order` otomatik atama
  - Owner kontrolleri: `perform_create()` ve `perform_update()` içinde owner kontrolü devam ediyor

**BookingProductViewSet:**
- **Actions:** `list`, `retrieve`, `create`, `update`, `destroy`
- **Permissions:**
  - `list`, `retrieve`: `AllowAny` (sadece `status=PUBLISHED`)
  - Mutasyonlar: `IsAuthenticated`, `IsPartner`

**BookingSlotViewSet:**
- **Actions:** `list`, `retrieve`, `create`, `update`, `destroy`
- **Permissions:**
  - `list`, `retrieve`: `AllowAny`
  - Mutasyonlar: `IsAuthenticated`, `IsPartner`

**BookingOrderViewSet:**
- **Actions:** `list`, `retrieve`, `create`, `update`, `destroy`
- **Permissions:**
  - `list`, `retrieve`: `IsAuthenticated` (sadece kendi siparişleri)
  - Mutasyonlar: `IsAuthenticated`, `IsMember` (create için)

**PartnerPublicProfileView:**
- **Action:** `retrieve` (RetrieveAPIView)
- **Permission:** `AllowAny`
- **Endpoint:** `/api/v1/partners/{slug}/`

**FavoriteViewSet (Güncel 2025-11-29):**
- **Actions:** `list`, `retrieve`, `create`, `destroy`
- **Permissions:**
  - `list`, `retrieve`: `IsAuthenticated` (sadece kendi favorileri)
  - Mutasyonlar: `IsAuthenticated`
- **Endpoint:** `/api/v1/favorites/`
- **Özellikler:** Kullanıcılar listing'leri favorilerine ekleyip çıkarabilir

### 📝 Serializer'lar

**Dosya:** `main_app/serializers.py`

**UserPublicSerializer:**
- **Fields:** `id`, `username`, `email`
- **Read-only:** Tüm alanlar

**ListingMediaSerializer:**
- **Fields:** `id`, `listing`, `image`, `is_cover`, `order`, `created_at`, `updated_at`
- **Validation:** `is_cover` kontrolü (her listing için tek kapak fotoğrafı)

**ListingSerializer:**
- **Fields:** Tüm Listing model alanları + `media` (nested)
- **Validation (Güncel 2025-11-30):** V1 zorunlu alan kontrolü (boat_type, location_province, year_built, brand_name, model_name, length_m, capacity_people, cabin_count, hull_type, license_type, engine_count, fuel_type, seller_type, contact_phone)
  - **Not:** `usage_type` alanı kaldırıldı, validation'dan çıkarıldı
- **Price validation:** `price_on_request=False` ise `price` zorunlu

**BookingProductSerializer:**
- **Fields:** `id`, `owner`, `title`, `slug`, `description`, `base_price`, `currency`, `status`, `capacity`, `created_at`, `updated_at`

**BookingSlotSerializer:**
- **Fields:** `id`, `product`, `product_title`, `start`, `end`, `capacity`, `remaining`, `price_override`, `is_active`, `created_at`, `updated_at`

**BookingOrderSerializer:**
- **Fields:** `id`, `buyer`, `product`, `slot`, `amount`, `currency`, `status`, `created_at`, `updated_at`

**PartnerPublicProfileSerializer:**
- **Fields:** PartnerProfile model alanları (public görünüm)

**Dosya:** `accounts/serializers.py` (Güncel 2025-11-30)

**RegisterSerializer:**
- **Fields:** `username`, `email`, `password`, `password_confirm`
- **Validation:** Şifre eşleşme kontrolü, email format kontrolü
- **Kullanım:** Kullanıcı kayıt işlemi için

**LoginSerializer:**
- **Fields:** `username` (veya `email`), `password`
- **Validation:** Kullanıcı doğrulama
- **Kullanım:** Kullanıcı giriş işlemi için (JWT token HttpOnly cookie olarak döner)

**UserSerializer:**
- **Fields:** `id`, `username`, `email`, `first_name`, `last_name`
- **Read-only:** `id`
- **Kullanım:** Kullanıcı profil bilgileri için (`/api/v1/users/me/` endpoint'i)

---

## 10) Authentication Sistemi — Cookie JWT (Güncel 2025-12-03)

### ✅ Durum: Tamamlandı

**Cookie JWT Authentication:**
- JWT token'ları HttpOnly cookie olarak set edilir
- Cookie'den okuyabilen custom authentication class: `CookieJWTAuthentication`
- Frontend'de `credentials: "include"` ile tüm API isteklerinde cookie'ler otomatik gönderilir

**Dosya:** `core/authentication.py`

```python
class CookieJWTAuthentication(BaseAuthentication):
    """JWT token'ları HttpOnly cookie'den okuyan authentication class"""
    def authenticate(self, request):
        # Cookie'den JWT token'ı okur ve doğrular
        # ...
```

**Settings Konfigürasyonu:**
- `REST_FRAMEWORK['DEFAULT_AUTHENTICATION_CLASSES']` içinde `CookieJWTAuthentication` eklenir
- CORS ayarları `credentials: "include"` için yapılandırılmıştır

**Frontend Entegrasyonu:**
- `lib/api.ts` içinde `request` fonksiyonuna `credentials: "include"` eklendi
- `lib/api/auth.ts` içinde login/register işlemleri cookie tabanlı çalışır
- `contexts/AuthContext.tsx` içinde cookie'den authentication durumu kontrol edilir

**API Endpoint'leri:**
- `POST /api/v1/auth/register/` — Kullanıcı kaydı (RegisterSerializer)
- `POST /api/v1/auth/login/` — Kullanıcı girişi (LoginSerializer, JWT token HttpOnly cookie olarak döner)
- `GET /api/v1/users/me/` — Mevcut kullanıcı bilgileri (UserSerializer, IsAuthenticated, CookieJWTAuthentication)

**Dosya:** `core_app/views.py` (Güncel 2025-11-30)
- Login/Register view'leri JWT token'ı HttpOnly cookie olarak set eder
- `/me` endpoint'i cookie'den authentication yapar

**Kullanım:**
- Login/Register işlemleri sonrası JWT token HttpOnly cookie olarak set edilir
- Tüm API isteklerinde cookie otomatik gönderilir (`credentials: "include"`)
- `/me` endpoint'i ile kullanıcı bilgileri alınabilir
- Logout işleminde cookie temizlenir

**Güncelleme (2025-12-03):**
- Frontend'de `lib/api.ts` dosyasındaki `request` fonksiyonuna `credentials: "include"` eklendi
- Bu sayede tüm API isteklerinde cookie'ler otomatik olarak gönderilir
- Backend'deki Cookie JWT authentication sistemi ile tam uyumlu çalışır

---

## 11) Email Setup (Güncel 2025-11-26)

### ✅ Durum: Tamamlandı

**SMTP E-posta Altyapısı:**
- Django backend projesine SMTP e-posta altyapısı kuruldu
- `.env` dosyasına e-posta ayarları eklendi
- `settings.py`'de email konfigürasyonu yapıldı

**Dokümantasyon:**
- Detaylı kurulum bilgileri: `backend/docs/BACKEND_EMAIL_SETUP.md`

**Kullanım:**
- İlan CRUD işlemlerinde email bildirimleri gönderilebilir
  - İlan oluşturulduğunda email bildirimi
  - İlan güncellendiğinde email bildirimi
  - İlan silindiğinde email bildirimi
  - Email altyapısı: SMTP (BACKEND_EMAIL_SETUP.md referansı)
- Kullanıcı kayıt/şifre sıfırlama gibi işlemlerde email gönderimi yapılabilir

---

## 12) Veritabanı — Durum & Plan
- **Durum:** RBAC V2 tamamlandı; Listing ve Booking modelleri genişletildi; migrations uygulanabilir durumda. Cookie JWT authentication aktif.  
- **Plan (sıradaki):**
  1. Korumalı `/profil` yönlendirmeleri  
  2. Role-based UI sekme görünürlüğü

---

## 13) Nginx (özet)
- `yatta.com.tr` → `127.0.0.1:3000` (proxy_pass)  
- `api.yatta.com.tr` → `127.0.0.1:8000`  
- **HTTP→HTTPS** kalıcı yönlendirme; **HSTS** aktif.  
- **Proxy başlıkları:** `X-Forwarded-For`, `X-Forwarded-Proto` set edilir.

---

## 14) Hızlı Sağlık Kontrol Komutları
```bash
# Servisler
sudo systemctl status yatta-next yatta-backend
journalctl -u yatta-next -n 50 --no-pager
journalctl -u yatta-backend -n 50 --no-pager

# HTTP başlık & CSS
curl -I https://yatta.com.tr/
CSS_URL=$(curl -s https://yatta.com.tr/yakindayiz | grep -oE '/_next/static/[^\"]+\.css' | head -1)
curl -I -L https://yatta.com.tr$CSS_URL | sed -n '1,8p'

# API sağlık
curl -s https://api.yatta.com.tr/health/ping
```

---

## 15) Kısa Yol Haritası (2 Hafta)
- **Hafta 1:** Role modeli, `User.role` FK, JWT login (cookie), CORS ayarları.  
- **Hafta 2:** `/login` & `/register`, korumalı `/profil`, Satıcı profil iskeleti, Light tema minör düzeltmeler.  
- **Riskler:** Cookie/CORS, form doğrulama; **2 gün tampon** ayrıldı.

---

## 16) Değişiklik Günlüğü
- **03.12.2025:** Frontend Cookie Credentials Fix - 401 Unauthorized çözümü. `lib/api.ts` dosyasındaki `request` fonksiyonuna `credentials: "include"` eklendi. Tüm API isteklerinde cookie'ler otomatik gönderilir.
- **03.12.2025:** RBAC V2.1 - seller grubu kaldırma, genel ilan yetkisi (IsAuthenticated). ListingViewSet ve ListingMediaViewSet permission sadeleştirmesi. Cookie JWT authentication sistemi tamamlandı.
- **01.12.2025:** `engine_info_note` alanı opsiyonel yapıldı (null=True, blank=True). Migration: `0010_alter_listing_engine_info_note.py`.
- **30.11.2025:** UsageType enum'u ve `Listing.usage_type` alanı kaldırıldı. SellerType enum güncellendi: `SAHİBİ` → `SAHİBİNDEN`, `EMLAKÇIDAN`, `BROKER`, `DİĞER`.
- **30.11.2025:** Cookie JWT authentication sistemi implementasyonu başladı. `CookieJWTAuthentication` class'ı eklendi.
- **26.11.2025:** Email setup dokümantasyonu eklendi. SMTP e-posta altyapısı kurulumu tamamlandı.
- **24.11.2025:** Listing ve Booking modelleri genişletildi; yeni enum'lar, alanlar, ViewSet'ler ve Serializer'lar eklendi. ListingMedia modeli ve API endpoint'leri tamamlandı.
- **Kasım 2025:** RBAC V2 tamamlandı; eski roller (`buyer`, `seller_booking`, `seller_listing`) taşındı ve temizlendi. Yeni rol yapısı: `admin`, `partner`, `member`, `integration` + `seller` grubu aktif.
- **07.11.2025:** Tema **Light only** olarak **kilitlendi**; Dark **V1.1 backlog**.
- **07.11.2025:** Dokümantasyon sadeleştirildi; üretim komutları ve sağlık kontrolleri tek yerde toplandı.

---

### Ek — Sık Kullanılan Komutlar (Cheat‑Sheet)
```bash
# FRONTEND
cd /home/yatta/apps/frontend
npm ci && npm run build
npm run start -- -p 3000
sudo systemctl restart yatta-next

# BACKEND
cd /home/yatta/apps/backend
source .venv/bin/activate
python manage.py migrate && python manage.py collectstatic --noinput
sudo systemctl restart yatta-backend

# NGINX/SSL (kontrol)
sudo nginx -t && sudo systemctl reload nginx
sudo systemctl status certbot || true
```


## Doküman Dizini (Kasım 2025)
- [2-frontend-01-operations-v1.md](../frontend:docs/2-frontend-01-operations-v1.md) — Operasyon: CI/CD, Nginx, Go-Live, CSS Fix, Sağlık
- [3-frontend-02-setup-v1.md](../frontend:docs/3-frontend-02-setup-v1.md) — İlk Kurulum & Local Prod Test
- [7-backend-03-db-env-migrate-v1.md](7-backend-03-db-env-migrate-v1.md) — .env, migrate/collectstatic, servis & sağlık
- [8-backend-04-rbac-v1-v2-migration-v1.md](8-backend-04-rbac-v1-v2-migration-v1.md) — RBAC V1→V2 geçiş dokümantasyonu

> Tema: **V1 = Light only (kilitli)**, **Dark = V1.1 (backlog)**  
> RBAC: **V2 aktif** — Roller: `admin`, `partner`, `member`, `integration` + Grup: `seller`

## Adım 8 — Integration (Servis Hesabı / API Key) — OPSİYONEL

### TL;DR
- **Amaç:** İnsan dışı servisler (otel/kanal entegrasyonları vb.) için güvenli erişim.
- **Rol:** `integration` (panele giriş YOK) — sadece API.
- **Kimlik Doğrulama:** `X-Api-Key: <prefix>.<secret>` formatı, veritabanında **hash** saklanır.
- **Kapsam (scope):** Anahtar başına izin kümeleri (örn. `pull_inventory`, `push_availability`).
- **Ağ güvenliği:** IP allowlist (CIDR), rate-limit, audit-log.

### Plan (özet)
1. **Model:** `IntegrationApiKey(user, key_prefix, key_hash, scopes, ip_allowlist, expires_at, is_active)`
2. **Auth Sınıfı:** `ApiKeyAuthentication` (DRF) — header okur, hash eşleşmesi yapar, süre/IP/scope kontrol eder.
3. **Permission:** `IsIntegration` (mevcut) + opsiyonel `HasScope(<name>)` dekoratörü.
4. **Endpointler:**
   - `POST /api/v1/integration/keys` (admin → anahtar üret/iptal/rotasyon)
   - `GET  /api/v1/integration/keys/mine` (integration → kendi anahtar meta)
   - `POST /api/v1/integration/verify` (entegratör test)
5. **Güvenlik:** 2FA (admin), HttpOnly admin oturumu, minimum scope, log ve alarm.

### Dosya/Modül Haritası (oluşturulacak)
- `accounts/models_integration.py` → **IntegrationApiKey** modeli
- `core/auth/api_key.py` → **ApiKeyAuthentication**
- `core/permissions_scopes.py` → **HasScope** yardımcıları (opsiyonel)
- `main_app/views_integration.py` → **verify** ve **key management** uçları
- `core/urls.py` → `path("api/v1/integration/", include(...))`
- `docs/INTEGRATION_API_KEY_TASLAK.md` → teknik ayrıntı ve kullanım

> Not: Bu bölüm **uygulama planı**dır; kod adımı Adım 8'de yapılacaktır.

