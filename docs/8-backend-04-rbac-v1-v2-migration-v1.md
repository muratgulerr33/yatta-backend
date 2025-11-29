# RBAC Rol ve Yetki Dokümanı (Kasım 2025)

## 🎯 Özet

Bu doküman, üretim sisteminde kullanılacak **sabit RBAC modelini** anlatır.

- **Roller:** `admin`, `partner`, `member`, `integration`

- **Grup:** `seller` (satılık ilan açma / yönetme yetkisi)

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

> **Önemli:** Yeni açılan `member` hesapları otomatik olarak `seller` grubuna dahil edilir. Bu sayede member kullanıcılar kayıt olduktan hemen sonra satılık ilan açabilirler. Bu davranış `accounts/serializers.py` içindeki `RegisterSerializer.create()` metodunda uygulanmaktadır.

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
# Listing mutasyonları → seller grubu şart
permission_classes = [IsAuthenticated, InSellerGroup]

# BookingProduct/Slot mutasyonları → partner rolü şart
permission_classes = [IsAuthenticated, IsPartner]

# Rezervasyon görüntüleme → member rolü şart
permission_classes = [IsAuthenticated, IsMember]
```

---

## 🧭 Next.js (UI) — Koşullu Sekme Görünürlüğü

**Dosya:** `app/profil/layout.tsx` (örnek, sunucu bileşeni)

```tsx
export default async function ProfilLayout({ children }) {
  const session = await getSession(); // HttpOnly JWT'ye göre
  const role = session?.user?.role;          // 'partner' | 'member' | 'admin'
  const inSeller = session?.user?.groups?.includes('seller');

  const tabs = [
    { href: '/profil/rezervasyonlar', label: 'Rezervasyonlar', show: true },
    { href: '/profil/ilanlar',        label: 'İlanlar',        show: inSeller },
    { href: '/profil/hizmetler',      label: 'Hizmetler',      show: role==='partner' },
    { href: '/profil/takvim',         label: 'Takvim',         show: role==='partner' },
    { href: '/profil/odemeler',       label: 'Ödemeler',       show: true },
    { href: '/profil/mesajlar',       label: 'Mesajlar',       show: true },
    { href: '/profil/hesabim',        label: 'Hesabım',        show: true },
  ].filter(t => t.show);

  return (<>{/* tabs render + children */}</>);
}
```

---

## 📂 URL Yapısı

### Public & Auth URL'leri

```
/ (public)
├─ login
├─ register
└─ profil                [auth, tek panel — noindex]
   ├─ rezervasyonlar     [auth]
   ├─ ilanlar            [in_group('seller')]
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

**Son Güncelleme:** Kasım 2025

