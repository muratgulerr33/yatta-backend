# RBAC Rol ve Yetki Dokümanı (Kasım 2025)

> **Not (Güncel Değil):** Bu dosya eski RBAC kurgusunun ve V1 → V2 geçişinin tarihçesini içerir. Şu an canlı kabul edilen sürüm **RBAC V2.1** olup seller rolü kaldırılmıştır. Güncel tablo için `12-backend-05-rbac-v2.1-member-default-v1.md` dosyasına bakın.

## 🎯 Özet

Bu doküman, üretim sisteminde kullanılacak **sabit RBAC modelini** anlatır.

- **Roller:** `admin`, `partner`, `member`, `integration`

- **Grup:** `seller` (satılık ilan açma / yönetme yetkisi) — **Not (2025-12-03):** Seller grubu artık zorunlu değil, genel ilan yetkisi tüm login kullanıcılar için açık (RBAC V2.1)

---

## 📋 RBAC Yapısı

```
RBAC
├─ roles
│  ├─ admin          # Yönetici (tam yetki)
│  ├─ partner        # Partner (rezervasyon/slot yönetimi)
│  ├─ member         # Üye (rezervasyon yapar)
│  └─ integration    # Servis Hesabı (API erişimi, UI yok)
└─ groups
   └─ seller         # Satılık ilan açma/düzenleme/silme yetkisi
```

---

## 🔐 RBAC Rol Modeli (Sabit Yapı)

| statü      | yetki özeti                                                | ekran linki | veritabanı slug / tipi |
|-----------|-------------------------------------------------------------|------------|------------------------|
| admin     | sistem yönetimi (tüm listing + booking + RBAC)             | `/admin`   | `admin` (Role)         |
| member    | müşteri (rezervasyon yapar); gerekirse ilan da açabilir    | `/profil`  | `member` (Role)        |
| partner   | takvimli / rezervasyonlu hizmet sahibi (işletme)           | `/profil`  | `partner` (Role)       |
| integration | servis / sistem hesabı, sadece API erişimi               | —          | `integration` (Role)   |
| seller    | satılık ilan açma/düzenleme yetkisi veren grup             | `/profil`  | `seller` (Django Group)|

> Not: `seller` grubu sadece `member` ve `partner` rollerine atanabilir. `admin` ve `integration` için kullanılmaz.

---

## 🛡️ DRF Permission Sınıfları

**Dosya:** `core/permissions.py`

```python
from rest_framework.permissions import IsAuthenticated

def _user_role_slug(user):
    """Kullanıcının Role slug'ını güvenli şekilde döndür (None olabilir)."""
    try:
        return getattr(getattr(user, 'role_link', None), 'role', None) and user.role_link.role.slug
    except Exception:
        return None

class IsPartner(IsAuthenticated):
    """Partner rolü kontrolü"""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return _user_role_slug(request.user) == 'partner'

class IsMember(IsAuthenticated):
    """Member rolü kontrolü"""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return _user_role_slug(request.user) == 'member'

class InSellerGroup(IsAuthenticated):
    """Seller grubu kontrolü"""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.user.groups.filter(name='seller').exists()

class IsAdmin(IsAuthenticated):
    """Admin kontrolü (superuser veya staff)"""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return bool(getattr(request.user, "is_superuser", False) or getattr(request.user, "is_staff", False))

# Geriye dönük uyumluluk: eski API ismi, rol slug'ı hâlâ 'partner'
class IsSellerBooking(IsPartner):
    pass

class IsSellerListing(InSellerGroup):
    pass

class IsBuyer(IsMember):
    pass
```

**Kullanım Örnekleri:**
```python
# Listing mutasyonları → artık sadece IsAuthenticated yeterli (RBAC V2.1)
permission_classes = [IsAuthenticated]  # Önceden: [IsAuthenticated, InSellerGroup]

# BookingProduct/Slot mutasyonları → partner rolü şart
permission_classes = [IsAuthenticated, IsPartner]

# Rezervasyon görüntüleme → member rolü şart
permission_classes = [IsAuthenticated, IsMember]
```

> **Not (2025-12-03 - RBAC V2.1):** `IsSellerListing` (alias: `InSellerGroup`) artık listing mutasyonları için kullanılmamaktadır. Tüm login kullanıcılar ilan oluşturabilir, güncelleyebilir ve silebilir (sadece kendi ilanları için).

---

## 🧭 Next.js (UI) — Koşullu Sekme Görünürlüğü

**Dosya:** `app/profil/layout.tsx` (örnek, sunucu bileşeni)

```tsx
export default async function ProfilLayout({ children }) {
  const session = await getSession(); // HttpOnly JWT'ye göre
  const role = session?.user?.role;          // 'partner' | 'member' | 'admin'
  const isAuthenticated = !!session?.user;   // Güncel 2025-12-03: inSeller yerine isAuthenticated

  const tabs = [
    { href: '/profil/rezervasyonlar', label: 'Rezervasyonlar', show: true },
    { href: '/profil/ilanlar',        label: 'İlanlar',        show: isAuthenticated }, // RBAC V2.1: artık tüm login kullanıcılar için
    { href: '/profil/hizmetler',      label: 'Hizmetler',      show: role==='partner' },
    { href: '/profil/takvim',         label: 'Takvim',         show: role==='partner' },
    { href: '/profil/odemeler',       label: 'Ödemeler',       show: true },
    { href: '/profil/mesajlar',       label: 'Mesajlar',       show: true },
    { href: '/profil/hesabim',        label: 'Hesabım',        show: true },
  ].filter(t => t.show);

  return (<>{/* tabs render + children */}</>);
}
```

> **Not (2025-12-03 - RBAC V2.1):** `ProfilTabs` component'inde `inSeller: boolean` prop'u `isAuthenticated: boolean` olarak değiştirildi. "Tekne İlanlarım" ve "İlan ver" tab'ları artık tüm login kullanıcılar için görünür.

---

## 📂 URL Yapısı

### Public & Auth URL'leri

```
/ (public)
├─ login
├─ register
└─ profil                [auth, tek panel — noindex]
   ├─ rezervasyonlar     [auth]
   ├─ ilanlar            [auth]  # RBAC V2.1: artık tüm login kullanıcılar için (önceden: in_group('seller'))
   ├─ hizmetler          [role=='partner']
   ├─ takvim             [role=='partner']
   ├─ odemeler           [auth]
   ├─ mesajlar           [auth]
   └─ hesabim            [auth]
```

### Kategoriler (public, SEO)

```
Kategoriler (public, SEO)
├─ konaklama/*
├─ kiralama/*
├─ turlar/*
├─ organizasyon/*
└─ satilik/*             # satılık yat/tekne ilanları (seller grubundaki üyeler yönetir)
```

> **Not:** Tek panel yapısı; `/seller/*` ve `/partner/*` ayrı panelleri **yok**. Sekmeler rol/grup şartıyla görünür.

---

## 📚 İlgili Dokümanlar

- [6-backend-project-doc-v1.md](6-backend-project-doc-v1.md) — Ana proje dokümantasyonu
- [7-backend-03-db-env-migrate-v1.md](7-backend-03-db-env-migrate-v1.md) — Veritabanı ve migration komutları

---

---

## 🔄 RBAC V2.1 — Seller Grubu Kaldırma (Güncel 2025-12-03)

### Özet

RBAC V2.1 ile seller grubu zorunluluğu kaldırıldı. Artık tüm login kullanıcılar (IsAuthenticated) ilan oluşturabilir, güncelleyebilir ve silebilir. Seller grubu silinmedi, sistemde kalmaya devam ediyor (ileride kullanılabilir).

### Değişiklikler

**Backend:**
- `ListingViewSet.get_permissions()`: `IsSellerListing()` permission'ı kaldırıldı, sadece `IsAuthenticated()` kaldı
- `ListingViewSet.mine` action: `permission_classes` içinden `IsSellerListing` kaldırıldı, sadece `IsAuthenticated` kaldı
- `ListingMediaViewSet.get_permissions()`: `IsSellerListing()` permission'ı kaldırıldı, sadece `IsAuthenticated()` kaldı
- Owner filtreleri korundu: Kullanıcılar sadece kendi ilanlarını güncelleyip silebilir
- ListingMedia owner kontrolleri aktif: `perform_create()` ve `perform_update()` içinde owner kontrolü devam ediyor
- Public endpoint'ler değişmedi: `list` ve `retrieve` action'ları hala `AllowAny()` permission kullanıyor

**Frontend:**
- `ProfilTabs` component'inde `inSeller: boolean` → `isAuthenticated: boolean` değişikliği
- "Tekne İlanlarım" ve "İlan ver" tab'larında `show: inSeller` → `show: isAuthenticated` değişikliği

### Etkilenen Endpoint'ler

| Endpoint | Önceki Permission | Yeni Permission (V2.1) |
|----------|-------------------|------------------------|
| `POST /api/v1/listings/` | `IsAuthenticated() + IsSellerListing()` | `IsAuthenticated()` |
| `PATCH /api/v1/listings/{slug}/` | `IsAuthenticated() + IsSellerListing()` | `IsAuthenticated()` |
| `DELETE /api/v1/listings/{slug}/` | `IsAuthenticated() + IsSellerListing()` | `IsAuthenticated()` |
| `GET /api/v1/listings/mine/` | `IsAuthenticated() + IsSellerListing()` | `IsAuthenticated()` |
| `POST /api/v1/listings/{id}/media/` | `IsAuthenticated() + IsSellerListing()` | `IsAuthenticated()` |
| `PATCH /api/v1/listings/{id}/media/{id}/` | `IsAuthenticated() + IsSellerListing()` | `IsAuthenticated()` |
| `DELETE /api/v1/listings/{id}/media/{id}/` | `IsAuthenticated() + IsSellerListing()` | `IsAuthenticated()` |

### Güvenlik Notları

- **Owner filtreleri korundu:** Kullanıcılar sadece kendi ilanlarını güncelleyip silebilir
- **ListingMedia owner kontrolleri aktif:** `perform_create()` ve `perform_update()` içinde owner kontrolü devam ediyor
- **Public endpoint'ler değişmedi:** `list` ve `retrieve` action'ları hala `AllowAny()` permission kullanıyor
- **Geriye dönük uyumluluk korundu:** Seller grubu silinmedi, sistemde kalmaya devam ediyor

### Dokümantasyon

Detaylı dokümantasyon: `backend/docs/ÖNEMLİ-rbac-listing-izin-sadeleştirme-v2.1.md`

---

**Son Güncelleme:** 03 Aralık 2025 — RBAC V2.1 değişiklikleri eklendi. Seller grubu zorunluluğu kaldırıldı, genel ilan yetkisi tüm login kullanıcılar için açık.

