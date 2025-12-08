# Backend RBAC V2.1 — Seller Kaldırıldı, Member Varsayılan Rol

> Tarih: 2025-12-07  
> Kapsam: **Seller** rolü/grubu kaldırılması ve yeni RBAC V2.1 düzeni (backend)

---

## 1. Özet

RBAC V2.1 ile projede legacy olarak kalan **seller** rolü ve Django Group kaydı tamamen kaldırılmıştır. Yeni kayıt olan kullanıcılar otomatik olarak **member** rolü ile oluşturulmaktadır.

**Temel Değişiklikler:**
- Seller rolü ve seller grubu sistemden temizlendi
- Yeni kullanıcılar otomatik olarak `member` rolüyle oluşturuluyor
- Artık sadece `member`, `admin`, `partner`, `integration` rolleri aktif
- Permission yapısı sadeleştirildi, `IsAuthenticated` ile genel ilan yetkisi tüm login kullanıcılar için açık

---

## 2. Roller ve İzinler (Güncel Durum)

### 2.1. Aktif Roller

| Rol | Slug | Açıklama | Varsayılan |
|-----|------|----------|------------|
| **Member** | `member` | Standart son kullanıcı | ✅ Evet |
| **Admin** | `admin` | Django admin / sistem yönetimi | ❌ Hayır |
| **Partner** | `partner` | Rezervasyon/slot yönetimi | ❌ Hayır |
| **Integration** | `integration` | API erişimi (UI yok) | ❌ Hayır |

### 2.2. Member Rolü Hakları (V1)

Member, platformda **standart kullanıcı** olarak düşünülür ve aşağıdaki haklara sahiptir:

**Temel İşlemler:**
- Kayıt / login / logout
- Profil bilgilerini güncelleme
- Hesap özetini ve kendi rezervasyonlarını görüntüleme

**Satılık Tekne İlanları:**
- Kendi ilanını oluşturma
- Kendi ilanını güncelleme
- Kendi ilanını silme
- Favorilere ekleme / favorilerden çıkarma

**Permission Class'ları:**
- `IsAuthenticated` — giriş yapmış tüm kullanıcılar için temel koruma
- `IsMember` (örn. `core.permissions.IsMember`) — `user.role == "member"` kontrolü

> **Not:** RBAC V2.1 ile seller grubu zorunluluğu kaldırıldı. Artık tüm login kullanıcılar (`IsAuthenticated`) ilan oluşturabilir, güncelleyebilir ve silebilir (sadece kendi ilanları için).

---

## 3. Seller Rolünün Kaldırılması

### 3.1. Neden Kaldırıldı?

- Seller akışı V1 sürümünde hiç kullanılmadı, sadece test kullanıcıları vardı
- Canlıya çıkmadan önce gereksiz ve kafa karıştırıcı bir rol olarak kalıyordu
- Hem Django admin tarafında hem de kod tarafında gereksiz branch'ler oluşmasına sebep oluyordu

### 3.2. Yapılan Temizlikler

**1. Django Group Kaydı:**
- Admin panelinden `seller` grubu silindi
- Grup üzerinde tanımlı permission'lar kaldırıldı

**2. Kod Referansları:**
- `seller` string/enum/constant referansları tarandı (RBAC raporu + kod araması)
- View, serializer, permission ve service katmanlarında seller'a özel branch'ler temizlendi
- Kullanıcı oluşturma veya rol atama akışlarında `seller` seçeneği kaldırıldı

**3. Doküman & Migration Kalıntıları:**
- Eski migration'larda ve tarihsel dokümanlarda `seller` hâlâ geçiyor; **değiştirilmedi** (geçmişi korumak için)
- Ancak **run-time** çalışan kodda ve aktif DB kayıtlarında seller referansı yok

---

## 4. Permission Class ve DRF Seviyesi

### 4.1. Permission Sınıfları

**Dosya:** `core/permissions.py`

```python
from rest_framework.permissions import IsAuthenticated

def _user_role_slug(user):
    """Kullanıcının Role slug'ını güvenli şekilde döndür (None olabilir)."""
    try:
        return getattr(getattr(user, 'role_link', None), 'role', None) and user.role_link.role.slug
    except Exception:
        return None

class IsMember(IsAuthenticated):
    """Member rolü kontrolü"""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return _user_role_slug(request.user) == 'member'

class IsPartner(IsAuthenticated):
    """Partner rolü kontrolü"""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return _user_role_slug(request.user) == 'partner'

class IsAdmin(IsAuthenticated):
    """Admin kontrolü (superuser veya staff)"""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return bool(getattr(request.user, "is_superuser", False) or getattr(request.user, "is_staff", False))
```

### 4.2. ViewSet Kullanımı

**ListingViewSet (RBAC V2.1):**
```python
class ListingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]  # Önceden: [IsAuthenticated, InSellerGroup]
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAuthenticated()]  # Artık seller grubu zorunlu değil
```

**ListingMediaViewSet (RBAC V2.1):**
```python
class ListingMediaViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]  # Önceden: [IsAuthenticated, InSellerGroup]
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAuthenticated()]  # Artık seller grubu zorunlu değil
```

> **Önemli:** Owner filtreleri korundu. Kullanıcılar sadece kendi ilanlarını güncelleyip silebilir.

---

## 5. Yeni Kullanıcı Kayıt Akışı

### 5.1. Register Endpoint

- **Endpoint:** `POST /api/v1/accounts/register/`
- **Kayıt Formu:** V1'de sadece **username + password** alacak şekilde sadeleştirildi
- **Opsiyonel Profil Alanları:** Telefon, şehir, ilçe vb. daha sonra **Profil** ekranından tamamlanacak

### 5.2. Otomatik `member` Rolü Atama

Yeni kayıt olan her kullanıcıya backend tarafında otomatik olarak:
- `user.role = "member"` atanır
- İlgili member permission set'i atanır

Böylece seller gibi ekstra rol tanımlamaya gerek kalmaz, tüm normal kullanıcılar tek tip davranır.

---

## 6. Testler

### 6.1. Manuel Test Checklist

RBAC V2.1 değişiklikleri sonrasında aşağıdaki senaryolar test edildi / edilmeli:

**1. Yeni Kullanıcı Kaydı:**
```bash
# Register endpoint'i ile yeni kullanıcı oluştur
curl -X POST http://127.0.0.1:8000/api/v1/accounts/register/ \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "password": "TestPass123!", "password_confirm": "TestPass123!"}'

# Django admin'den veya /api/v1/accounts/me/ cevabından role == "member" olduğunu doğrula
curl -b cookies.txt http://127.0.0.1:8000/api/v1/accounts/me/
```

**2. Seller Kalıntısı Kontrolü:**
```bash
# Django admin → Groups: seller grubu görünmemeli
python manage.py shell -c "from django.contrib.auth.models import Group; print(list(Group.objects.values_list('name', flat=True)))"

# Django admin → Users: role = seller olan kullanıcı olmamalı
python manage.py shell -c "from accounts.models import UserRole; from accounts.models import Role; seller_role = Role.objects.filter(slug='seller').first(); print('Seller role exists:', seller_role is not None)"
```

**3. Member ile İlan İşlemleri:**
- Login ol
- Satılık tekne ilanı oluştur, düzenle, sil
- Favori ekle/çıkar
- Bu işlemler sırasında permission hatası (403) almamalısın

**4. Guest Davranışı:**
- Guest kullanıcı olarak ilan liste sayfasını aç
- İlan oluşturma/düzenleme uçlarına doğrudan istek atarsan 401/403 görmelisin

### 6.2. Terminal Komutları

```bash
# RBAC V2.1 seed (roller + grup)
python3 manage.py seed_roles

# Roller kontrol
python3 manage.py shell -c "from accounts.models import Role; print(sorted(Role.objects.values_list('slug', flat=True)))"

# Kullanıcı test
python3 manage.py shell -c "from django.contrib.auth import get_user_model; U=get_user_model(); u=U.objects.first(); print(u.username, getattr(getattr(getattr(u,'role_link',None),'role',None),'slug',None))"
```

**Beklenen Çıktı:**
- Roller: `['admin', 'integration', 'member', 'partner']`
- Seller rolü/grup: Yok

---

## 7. Güvenlik ve Geridönüşüm Notları

### 7.1. Migration'lar

Eski migration dosyalarındaki seller referansları tarihsel veri olduğu için olduğu gibi bırakıldı. Yeni migration'lar, seller rolü olmadan çalışan güncel durumu temsil ediyor.

### 7.2. DB Temizliği

- Test ortamında seller grubuna bağlı aktif kullanıcı bulunmadığı teyit edildi
- Gerekirse prod öncesi DB'de `role = "seller"` olan kullanıcı var mı diye ekstra bir script ile kontrol edilebilir

### 7.3. Kod Seviyesi Güvenlik

- Tüm aktif permission kontrol noktalarında seller branch'leri kaldırıldı
- Kullanıcı rolü enum'ları/choice alanları seller'sız hale getirildi
- Owner filtreleri korundu: Kullanıcılar sadece kendi ilanlarını güncelleyip silebilir

---

## 8. Gelecek Notları

### 8.1. V2.2 ve Sonrası

Bu doküman, ileride yeni roller eklenirken veya mevcut member hakları genişletilirken referans olarak kullanılacaktır.

**Olası Geliştirmeler:**
- Yeni roller eklenmesi durumunda bu dosya güncellenmeli
- Member hakları genişletilirse Bölüm 2.2 güncellenmeli
- Permission class'larına yeni kontroller eklenirse Bölüm 4 güncellenmeli

### 8.2. Dokümantasyon Entegrasyonu

Bu özet, aşağıdaki ana dokümanlara referans olarak eklenmelidir:
- `6-backend-project-doc-v1.md` → RBAC bölümü altına "RBAC V2.1 — seller rolü kaldırılması" başlığı
- `8-backend-04-rbac-v1-v2-migration-v1.md` → V1 → V2.1 geçiş notları

---

## 9. İlgili Dokümanlar

- `6-backend-project-doc-v1.md` — Ana backend proje dokümantasyonu
- `8-backend-04-rbac-v1-v2-migration-v1.md` — RBAC V1 → V2 geçiş tarihçesi (legacy)
- `core/permissions.py` — Permission class'ları implementasyonu
- `accounts/models.py` — Role ve UserRole modelleri

---

**Son Güncelleme:** 2025-12-07 — RBAC V2.1 seller rolü kaldırma ve member varsayılan rol implementasyonu
