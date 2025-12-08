# DRF Permission Class - Sıfırdan Öğrenme Rehberi 🌳

## 📚 İçindekiler
1. [Temel Kavramlar](#temel-kavramlar)
2. [Ağaç Yapısı - Nasıl Çalışıyor?](#ağaç-yapısı)
3. [Nasıl Saklanıyor?](#nasıl-saklanıyor)
4. [Nasıl Yönetiliyor?](#nasıl-yönetiliyor)
5. [Bağlantılar - Nereden Nereye?](#bağlantılar)
6. [Adım Adım Örnek Senaryolar](#örnek-senaryolar)
7. [Kendi Permission Class'ını Yazma](#kendi-permission-class-yazma)

---

## 🎯 Temel Kavramlar

### Permission Class Nedir?
**Permission Class = Yetki Kontrolü Yapan Python Sınıfı**

Basitçe: "Bu kullanıcı bu işlemi yapabilir mi?" sorusunu cevaplayan bir Python class'ı.

```python
# Örnek: IsMember permission class'ı
class IsMember:
    def has_permission(self, request, view):
        # "Bu kullanıcı member mı?" kontrolü yap
        return request.user.role == 'member'
```

### Neden Kullanılır?
- ✅ API endpoint'lerine kimler erişebilir kontrolü
- ✅ Rol bazlı yetkilendirme (member, partner, admin)
- ✅ Object-level kontrol (sadece kendi kayıtlarını düzenleme)
- ✅ Dinamik kontrol (request, user, objeye göre)

---

## 🌳 Ağaç Yapısı - Nasıl Çalışıyor?

### 1. Genel Akış Şeması

```
┌─────────────────────────────────────────────────────────────┐
│                    KULLANICI REQUEST YAPAR                   │
│              GET /api/v1/listings/ (örnek)                   │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              DRF REQUEST'I YAKALAR                           │
│         (Django REST Framework Middleware)                  │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│           AUTHENTICATION (Kimlik Doğrulama)                  │
│    "Bu kullanıcı kim? Token geçerli mi?"                    │
│                                                              │
│  ✅ Geçerli → request.user = User objesi                     │
│  ❌ Geçersiz → request.user = AnonymousUser                 │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│           PERMISSION (Yetki Kontrolü)                        │
│    "Bu kullanıcı bu işlemi yapabilir mi?"                   │
│                                                              │
│  View'daki permission_classes listesindeki                  │
│  TÜM permission class'ları çalıştırılır                      │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│         PERMISSION CLASS'LARI ÇALIŞIR                        │
│                                                              │
│  [IsAuthenticated, IsMember]                                │
│                                                              │
│  1. IsAuthenticated.has_permission() → True/False           │
│  2. IsMember.has_permission() → True/False                   │
│                                                              │
│  ✅ HEPsi True → İşlem yapılır                              │
│  ❌ Bir tanesi False → 403 Forbidden hatası                 │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              VIEW ÇALIŞIR                                    │
│         (Listeleme, Oluşturma, vb.)                         │
└─────────────────────────────────────────────────────────────┘
```

### 2. Detaylı Ağaç Yapısı

```
DRF PERMISSION SİSTEMİ
│
├── 📁 settings.py (Global Ayarlar)
│   └── REST_FRAMEWORK
│       └── DEFAULT_PERMISSION_CLASSES
│           └── ['rest_framework.permissions.IsAuthenticated']
│               └── ⚠️  Tüm view'lar için varsayılan (override edilebilir)
│
├── 📁 permissions.py (Custom Permission Class'ları)
│   ├── class IsMember(IsAuthenticated)
│   │   ├── has_permission(request, view) → True/False
│   │   └── has_object_permission(request, view, obj) → True/False
│   │
│   ├── class IsPartner(IsAuthenticated)
│   │   └── has_permission(request, view) → True/False
│   │
│   └── ~~class InSellerGroup(IsAuthenticated)~~ (artık kullanılmamaktadır - 2025-12-03)
│       └── ~~has_permission(request, view) → True/False~~
│
├── 📁 views_api.py (View'lar - Permission Kullanımı)
│   ├── class ListingViewSet(viewsets.ModelViewSet)
│   │   ├── permission_classes = [IsAuthenticated]  ← Class seviyesi
│   │   │
│   │   └── def get_permissions(self)  ← Action bazlı
│   │       ├── if action == 'list':
│   │       │   return [AllowAny()]  ← Herkes görebilir
│   │       └── else:
│   │           return [IsAuthenticated(), IsMember()]  ← Sadece member
│   │
│   └── @action(permission_classes=[IsMember])  ← Method seviyesi
│       def mine(self, request):
│           ...
│
└── 📁 urls.py (URL Routing)
    └── router.register('listings', ListingViewSet)
        └── URL'ler otomatik oluşturulur
            ├── GET /api/v1/listings/ → list action
            ├── POST /api/v1/listings/ → create action
            └── GET /api/v1/listings/{id}/ → retrieve action
```

---

## 💾 Nasıl Saklanıyor?

### ÖNEMLİ: DRF Permission Class'ları VERİTABANINDA SAKLANMAZ!

```
┌─────────────────────────────────────────────────────────────┐
│              SAKLAMA YERİ                                   │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ❌ VERİTABANINDA YOK                                        │
│     - auth_permission tablosunda yok                         │
│     - Herhangi bir DB tablosunda yok                         │
│                                                              │
│  ✅ PYTHON DOSYALARINDA SAKLANIR                             │
│     📁 core/permissions.py                                    │
│        └── class IsMember: ...                              │
│                                                              │
│     📁 main_app/views_api.py                                 │
│        └── permission_classes = [IsMember]                  │
│                                                              │
│  ✅ ÇALIŞMA ZAMANINDA (Runtime)                             │
│     - Python import edildiğinde yüklenir                    │
│     - Her request'te çalıştırılır                             │
│     - Memory'de (RAM'de) tutulur                             │
└─────────────────────────────────────────────────────────────┘
```

### Saklama Yeri Detayları

```python
# 1. Permission Class Tanımı (core/permissions.py)
class IsMember(IsAuthenticated):
    """Bu class Python dosyasında saklanır"""
    def has_permission(self, request, view):
        return request.user.role_link.role.slug == 'member'

# 2. View'da Kullanımı (main_app/views_api.py)
class ListingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsMember]
    # ↑ Bu liste Python kodunda, DB'de değil

# 3. Çalışma Zamanı
# - Python import edildiğinde class'lar yüklenir
# - Her request geldiğinde permission class'ları çalıştırılır
# - Sonuçlar memory'de tutulur (geçici)
```

### Django Permission vs DRF Permission Saklama

```
┌─────────────────────────────────────────────────────────────┐
│         DJANGO PERMISSION                                   │
├─────────────────────────────────────────────────────────────┤
│  📊 Veritabanında Saklanır                                  │
│     └── auth_permission tablosu                             │
│         ├── id: 1                                            │
│         ├── name: "Can add listing"                         │
│         ├── codename: "add_listing"                         │
│         └── content_type_id: 10                              │
│                                                              │
│  ✅ Kalıcı (DB'de)                                           │
│  ✅ Admin panelden görülebilir                               │
│  ❌ Kod değişikliği gerektirir (yeni permission için)      │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│         DRF PERMISSION CLASS                                 │
├─────────────────────────────────────────────────────────────┤
│  📁 Python Dosyasında Saklanır                              │
│     └── core/permissions.py                                  │
│         └── class IsMember: ...                            │
│                                                              │
│  ✅ Esnek (her şey yazılabilir)                              │
│  ✅ Kodda görünür (kolay debug)                              │
│  ❌ Veritabanında yok (kalıcı değil)                         │
│  ❌ Admin panelden görünmez                                  │
└─────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Nasıl Yönetiliyor?

### 1. Oluşturma (Tanımlama)

```python
# 📁 core/permissions.py

# Adım 1: BasePermission'dan türet (veya hazır class'lardan)
from rest_framework.permissions import BasePermission, IsAuthenticated

# Adım 2: Kendi permission class'ını yaz
class IsMember(IsAuthenticated):
    """Sadece member rolüne izin ver"""
    
    def has_permission(self, request, view):
        # Önce üst class'ı kontrol et (IsAuthenticated)
        if not super().has_permission(request, view):
            return False
        
        # Sonra kendi kontrolünü yap
        return request.user.role_link.role.slug == 'member'
```

### 2. Kullanma (View'da)

```python
# 📁 main_app/views_api.py

# Yöntem 1: Class seviyesinde (tüm action'lar için)
class ListingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsMember]
    # ↑ Tüm action'lar için geçerli

# Yöntem 2: Action bazlı (her action için farklı)
class ListingViewSet(viewsets.ModelViewSet):
    def get_permissions(self):
        if self.action == 'list':
            return [AllowAny()]  # Herkes görebilir
        elif self.action == 'create':
            return [IsAuthenticated(), IsMember()]  # Sadece member
        return [IsAuthenticated()]  # Diğerleri için

# Yöntem 3: Method seviyesinde (sadece bir method için)
class ListingViewSet(viewsets.ModelViewSet):
    @action(detail=False, permission_classes=[IsMember])
    def mine(self, request):
        # Sadece bu method için IsMember gerekli
        return Response(...)
```

### 3. Güncelleme (Değiştirme)

```python
# Permission class'ını değiştirmek için:

# 1. core/permissions.py dosyasını aç
# 2. Class'ı düzenle
class IsMember(IsAuthenticated):
    def has_permission(self, request, view):
        # Yeni kontrol ekle
        if not super().has_permission(request, view):
            return False
        
        # Eski: Sadece member kontrolü
        # return request.user.role_link.role.slug == 'member'
        
        # Yeni: Member + aktif kontrolü
        return (request.user.role_link.role.slug == 'member' and
                request.user.is_active)

# 3. View'da kullanım aynı kalır (değişiklik gerekmez)
```

### 4. Silme (Kaldırma)

```python
# Permission class'ını kaldırmak için:

# 1. View'dan kaldır
class ListingViewSet(viewsets.ModelViewSet):
    # permission_classes = [IsAuthenticated, IsMember]  ← Kaldır
    permission_classes = [IsAuthenticated]  # Sadece login kontrolü

# 2. (Opsiyonel) Permission class'ını sil
# core/permissions.py dosyasından class IsMember'ı silebilirsin
# Ama başka yerde kullanılıyorsa hata verir!
```

---

## 🔗 Bağlantılar - Nereden Nereye?

### Tam Bağlantı Şeması

```
┌─────────────────────────────────────────────────────────────┐
│                    BAŞLANGIÇ NOKTASI                        │
│              Kullanıcı API Request Yapar                      │
│              GET /api/v1/listings/                            │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  1. URL ROUTING (urls.py)                                     │
│     └── router.register('listings', ListingViewSet)           │
│         └── URL eşleştirmesi yapılır                          │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  2. VIEW BULUNUR (views_api.py)                               │
│     └── class ListingViewSet(viewsets.ModelViewSet)           │
│         └── Bu view çalıştırılacak                            │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  3. SETTINGS KONTROLÜ (settings.py)                          │
│     └── REST_FRAMEWORK['DEFAULT_PERMISSION_CLASSES']         │
│         └── Varsayılan: ['IsAuthenticated']                  │
│             └── ⚠️  View'da override edilmediyse bu kullanılır│
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  4. VIEW PERMISSION KONTROLÜ (views_api.py)                  │
│     ├── permission_classes = [IsAuthenticated, IsMember]     │
│     │   └── Class seviyesinde tanımlı                       │
│     │                                                         │
│     └── VEYA get_permissions() metodu                        │
│         └── Action bazlı farklı permission'lar               │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  5. PERMISSION CLASS'LARI ÇALIŞTIRILIR (permissions.py)     │
│     ├── IsAuthenticated.has_permission()                     │
│     │   └── request.user.is_authenticated kontrolü          │
│     │                                                         │
│     └── IsMember.has_permission()                            │
│         └── request.user.role_link.role.slug == 'member'     │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  6. SONUÇ                                                    │
│     ├── ✅ Tüm permission'lar True → View çalışır            │
│     └── ❌ Bir tanesi False → 403 Forbidden hatası           │
└─────────────────────────────────────────────────────────────┘
```

### Dosya Bağlantıları

```
📁 Proje Yapısı
│
├── 📁 core/
│   ├── 📄 settings.py
│   │   └── REST_FRAMEWORK['DEFAULT_PERMISSION_CLASSES']
│   │       └── ⬇️  Varsayılan permission (tüm view'lar için)
│   │
│   └── 📄 permissions.py
│       ├── class IsMember(IsAuthenticated)
│       ├── class IsPartner(IsAuthenticated)
│       └── ~~class InSellerGroup(IsAuthenticated)~~ (artık kullanılmamaktadır - 2025-12-03)
│           └── ~~⬇️  Import edilir~~
│
├── 📁 main_app/
│   ├── 📄 views_api.py
│   │   └── from core.permissions import IsMember
│   │       └── ⬇️  Kullanılır
│   │           └── permission_classes = [IsMember]
│   │
│   └── 📄 urls_api.py
│       └── router.register('listings', ListingViewSet)
│           └── ⬇️  URL eşleştirmesi
│
└── 📁 accounts/
    └── 📄 models.py
        └── User, Role, UserRole modelleri
            └── ⬆️  Permission class'ları bu modelleri kullanır
```

---

## 📖 Adım Adım Örnek Senaryolar

### Senaryo 1: Basit İlan Listeleme (Herkes Görebilir)

```python
# 1. View tanımla
class ListingViewSet(viewsets.ModelViewSet):
    permission_classes = [AllowAny]  # Herkes görebilir
    
    def list(self, request):
        listings = Listing.objects.all()
        return Response(ListingSerializer(listings, many=True).data)

# 2. Kullanıcı request yapar
# GET /api/v1/listings/

# 3. DRF akışı:
#    - URL eşleşir → ListingViewSet.list() çalışacak
#    - Permission kontrolü: AllowAny → Her zaman True
#    - ✅ İzin verildi → list() metodu çalışır
#    - Response döner
```

**Ağaç Şeması:**
```
Request → URL → View → AllowAny (True) → list() → Response
```

---

### Senaryo 2: İlan Oluşturma (Sadece Member)

```python
# 1. Permission class tanımla
class IsMember(IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.user.role_link.role.slug == 'member'

# 2. View'da kullan
class ListingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsMember]
    
    def create(self, request):
        serializer = ListingSerializer(data=request.data)
        serializer.save(owner=request.user)
        return Response(serializer.data)

# 3. Senaryo A: Member kullanıcı
#    POST /api/v1/listings/
#    - IsAuthenticated → True (login olmuş)
#    - IsMember → True (rolü member)
#    - ✅ İzin verildi → create() çalışır

# 4. Senaryo B: Partner kullanıcı
#    POST /api/v1/listings/
#    - IsAuthenticated → True (login olmuş)
#    - IsMember → False (rolü partner, member değil)
#    - ❌ İzin reddedildi → 403 Forbidden hatası
```

**Ağaç Şeması:**
```
Request (Member)
  ↓
IsAuthenticated → ✅ True (login olmuş)
  ↓
IsMember → ✅ True (rolü member)
  ↓
create() → ✅ Çalışır

---

Request (Partner)
  ↓
IsAuthenticated → ✅ True (login olmuş)
  ↓
IsMember → ❌ False (rolü partner)
  ↓
403 Forbidden → ❌ Hata döner
```

---

### Senaryo 3: Sadece Kendi İlanını Güncelleme

```python
# 1. Object-level permission tanımla
class IsListingOwner(IsAuthenticated):
    def has_object_permission(self, request, view, obj):
        # Sadece ilan sahibi güncelleyebilir
        return obj.owner == request.user

# 2. View'da kullan
class ListingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsListingOwner]
    
    def update(self, request, pk=None):
        listing = Listing.objects.get(pk=pk)
        # has_object_permission otomatik çalışır
        serializer = ListingSerializer(listing, data=request.data)
        serializer.save()
        return Response(serializer.data)

# 3. Senaryo A: İlan sahibi
#    PATCH /api/v1/listings/123/
#    - IsAuthenticated → True
#    - IsListingOwner.has_object_permission() → True (owner == user)
#    - ✅ İzin verildi → update() çalışır

# 4. Senaryo B: Başkasının ilanı
#    PATCH /api/v1/listings/123/
#    - IsAuthenticated → True
#    - IsListingOwner.has_object_permission() → False (owner != user)
#    - ❌ İzin reddedildi → 403 Forbidden hatası
```

**Ağaç Şeması:**
```
Request (Kendi İlanı)
  ↓
IsAuthenticated → ✅ True
  ↓
IsListingOwner.has_object_permission(listing)
  ↓
listing.owner == request.user → ✅ True
  ↓
update() → ✅ Çalışır

---

Request (Başkasının İlanı)
  ↓
IsAuthenticated → ✅ True
  ↓
IsListingOwner.has_object_permission(listing)
  ↓
listing.owner == request.user → ❌ False
  ↓
403 Forbidden → ❌ Hata döner
```

---

### Senaryo 4: Action Bazlı Farklı Yetkiler

```python
class ListingViewSet(viewsets.ModelViewSet):
    def get_permissions(self):
        # Her action için farklı permission
        if self.action == 'list':
            return [AllowAny()]  # Herkes görebilir
        elif self.action == 'retrieve':
            return [AllowAny()]  # Herkes detay görebilir
        elif self.action == 'create':
            return [IsAuthenticated(), IsMember()]  # Sadece member oluşturabilir
        elif self.action in ['update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsListingOwner()]  # Sadece sahip düzenleyebilir
        return [IsAuthenticated()]  # Diğerleri için sadece login

# Senaryo: Farklı action'lar
# GET /api/v1/listings/ → list → AllowAny → ✅ Herkes
# POST /api/v1/listings/ → create → IsMember → ✅ Sadece member
# PATCH /api/v1/listings/123/ → update → IsListingOwner → ✅ Sadece sahip
```

**Ağaç Şeması:**
```
GET /api/v1/listings/
  ↓
action = 'list'
  ↓
get_permissions() → [AllowAny()]
  ↓
✅ Herkes görebilir

---

POST /api/v1/listings/
  ↓
action = 'create'
  ↓
get_permissions() → [IsAuthenticated(), IsMember()]
  ↓
✅ Sadece member oluşturabilir

---

PATCH /api/v1/listings/123/
  ↓
action = 'update'
  ↓
get_permissions() → [IsAuthenticated(), IsListingOwner()]
  ↓
✅ Sadece sahip güncelleyebilir
```

---

## ✍️ Kendi Permission Class'ını Yazma

### Adım 1: Temel Yapı

```python
# 📁 core/permissions.py

from rest_framework.permissions import BasePermission, IsAuthenticated

# Yöntem 1: Sıfırdan yaz (BasePermission'dan türet)
class MyCustomPermission(BasePermission):
    """Kendi permission class'ın"""
    
    def has_permission(self, request, view):
        """
        Her request için çalışır
        Return: True (izin var) veya False (izin yok)
        """
        # Kontrol mantığını yaz
        return True  # veya False

# Yöntem 2: Mevcut class'tan türet (önerilen)
class IsMember(IsAuthenticated):
    """Sadece member rolüne izin ver"""
    
    def has_permission(self, request, view):
        # Önce üst class'ı kontrol et
        if not super().has_permission(request, view):
            return False
        
        # Sonra kendi kontrolünü yap
        return request.user.role_link.role.slug == 'member'
```

### Adım 2: Object-Level Permission (Belirli Obje İçin)

```python
class IsListingOwner(IsAuthenticated):
    """Sadece ilan sahibi işlem yapabilir"""
    
    def has_permission(self, request, view):
        # Genel kontrol (her request için)
        return super().has_permission(request, view)
    
    def has_object_permission(self, request, view, obj):
        """
        Belirli bir obje için kontrol
        obj: Listing, User, vb. model instance'ı
        """
        # Sadece ilan sahibi
        return obj.owner == request.user
```

### Adım 3: Karmaşık Mantık

```python
class IsMemberAndActive(IsAuthenticated):
    """Sadece aktif member'lar"""
    
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        
        # Birden fazla kontrol
        is_member = request.user.role_link.role.slug == 'member'
        is_active = request.user.is_active
        # Not: Seller grubu kontrolü artık kullanılmamaktadır (2025-12-03)
        # has_seller_group = request.user.groups.filter(name='seller').exists()
        
        return is_member and is_active
```

### Adım 4: View'da Kullan

```python
# 📁 main_app/views_api.py

from core.permissions import IsMemberAndActive

class ListingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsMemberAndActive]
    # ↑ Artık sadece aktif member'lar erişebilir
```

---

## 🎓 Özet - Hızlı Referans

### Permission Class Yapısı
```
class MyPermission(BasePermission):
    def has_permission(self, request, view):
        # Genel kontrol
        return True/False
    
    def has_object_permission(self, request, view, obj):
        # Obje bazlı kontrol
        return True/False
```

### View'da Kullanım
```python
# Class seviyesi
permission_classes = [IsAuthenticated, IsMember]

# Action bazlı
def get_permissions(self):
    if self.action == 'list':
        return [AllowAny()]
    return [IsAuthenticated()]

# Method seviyesi
@action(permission_classes=[IsMember])
def mine(self, request):
    ...
```

### Akış
```
Request → URL → View → Permission Kontrolü → View Çalışır / 403 Hata
```

### Saklama
- ❌ Veritabanında yok
- ✅ Python dosyalarında (core/permissions.py)
- ✅ Çalışma zamanında (runtime) memory'de

### Yönetim
- ✅ Kod düzenleme ile
- ✅ View'da permission_classes ile
- ✅ get_permissions() ile action bazlı

---

## 🚀 Sonuç

DRF Permission Class'ları:
- **Saklanma:** Python dosyalarında (DB'de değil)
- **Yönetim:** Kod düzenleme ile
- **Bağlantı:** settings.py → permissions.py → views_api.py → urls.py
- **Çalışma:** Her request'te otomatik kontrol edilir
- **Esneklik:** Her türlü karmaşık mantık yazılabilir

Artık DRF Permission Class sistemini tam olarak anlıyorsun! 🎉

