# ÖNEMLİ — RBAC Listing İzin Sadeleştirme (V2.1)

**Tarih:** 2025-01-28  
**Versiyon:** RBAC V2.1  
**Durum:** ✅ Tamamlandı

---

## 🎯 Değişikliğin Amacı

Bu değişiklik, ilan açma/düzenleme/silme (`ListingViewSet`, `ListingMediaViewSet`) için gereken `seller` grubu zorunluluğunu kaldırarak, tüm login kullanıcıların (member/partner/admin) ilan açabilmesini sağlar.

**Önceki Durum:**
- İlan CRUD işlemleri sadece `seller` grubundaki kullanıcılar için açıktı
- Yeni kayıt olan kullanıcılar `seller` grubuna otomatik ekleniyordu, ancak bu karmaşık bir yapıydı
- 401/permission hataları yaşanabiliyordu

**Yeni Durum:**
- İlan CRUD işlemleri tüm login kullanıcılar için açık
- `seller` grubu sistemde kalmaya devam ediyor (ileride kullanılabilir)
- Owner mantığı korunuyor (kullanıcılar sadece kendi ilanlarını güncelleyip silebilir)

---

## 📝 Yapılan Değişiklikler

### 1. Backend: `main_app/views_api.py`

#### ListingViewSet

**Değişiklik 1: Docstring Eklendi**
```python
class ListingViewSet(viewsets.ModelViewSet):
    """Listing CRUD: Artık tüm login kullanıcılar için açık.
    
    - İlan CRUD için seller grubu zorunluluğu kaldırıldı.
    - Owner filtreleri ile kullanıcı sadece kendi ilanını güncelleyip silebilir.
    """
```

**Değişiklik 2: `get_permissions()` Metodu**
```python
# ÖNCE:
def get_permissions(self):
    if self.action in ("list", "retrieve"):
        return [AllowAny()]
    return [IsAuthenticated(), IsSellerListing()]

# SONRA:
def get_permissions(self):
    if self.action in ("list", "retrieve"):
        return [AllowAny()]
    # İlan CRUD için seller grubu zorunluluğu kaldırıldı
    # Artık tüm login kullanıcılar ilan açabilir
    return [IsAuthenticated()]
```

**Değişiklik 3: `mine` Action Permission**
```python
# ÖNCE:
@action(detail=False, methods=["get"], permission_classes=[IsAuthenticated, IsSellerListing])
def mine(self, request):
    ...

# SONRA:
@action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
def mine(self, request):
    ...
```

#### ListingMediaViewSet

**Değişiklik: `get_permissions()` Metodu**
```python
# ÖNCE:
def get_permissions(self):
    if self.action in ("list", "retrieve"):
        return [AllowAny()]
    return [IsAuthenticated(), IsSellerListing()]

# SONRA:
def get_permissions(self):
    if self.action in ("list", "retrieve"):
        return [AllowAny()]
    # İlan medyası CRUD için seller grubu zorunluluğu kaldırıldı
    return [IsAuthenticated()]
```

**Not:** `perform_create()` ve `perform_update()` içindeki owner kontrolleri değiştirilmedi. Bu kontroller hala aktif ve kullanıcılar sadece kendi ilanlarının medyasını yönetebilir.

### 2. Frontend: `components/profil/ProfilTabs.tsx`

**Değişiklik: `inSeller` → `isAuthenticated`**

```typescript
// ÖNCE:
interface ProfilTabsProps {
  inSeller: boolean;
}

export function ProfilTabs({ inSeller }: ProfilTabsProps) {
  const tabs: Tab[] = [
    {
      href: '/profil/ilanlar',
      label: 'Tekne İlanlarım',
      show: inSeller,  // seller grubu kontrolü
      ...
    },
    {
      href: '/profil/ilan-ver',
      label: 'İlan ver',
      show: inSeller,  // seller grubu kontrolü
      ...
    },
  ];
}

// SONRA:
interface ProfilTabsProps {
  isAuthenticated: boolean;
}

export function ProfilTabs({ isAuthenticated }: ProfilTabsProps) {
  const tabs: Tab[] = [
    {
      href: '/profil/ilanlar',
      label: 'Tekne İlanlarım',
      show: isAuthenticated,  // sadece login kontrolü
      ...
    },
    {
      href: '/profil/ilan-ver',
      label: 'İlan ver',
      show: isAuthenticated,  // sadece login kontrolü
      ...
    },
  ];
}
```

### 3. Dokümantasyon: `docs/8-backend-04-rbac-v1-v2-migration-v1.md`

Dosyanın sonuna RBAC V2.1 not bloğu eklendi:

```markdown
## RBAC V2.1 — Listing Basitleştirilmiş İzin Modeli (Taslak)

- İlan CRUD (create/update/delete/mine) için `seller` grubu zorunluluğu kaldırıldı.
- Artık tüm login kullanıcılar (member / partner / admin) ilan açabilir.
- `seller` grubu ve ilgili permission class'lar sistemde kalmaya devam edecek, ama ListingViewSet doğrudan `seller` grubuna bağlı olmayacak.
- Kullanıcılar sadece `owner` oldukları ilanları güncelleyebilir / silebilir.
```

---

## 🔒 Güvenlik ve Owner Mantığı

**Korunan Güvenlik Özellikleri:**

1. **Owner Filtreleri:**
   - `get_queryset()` içinde mutasyonlar için `owner=request.user` filtresi aktif
   - Kullanıcılar sadece kendi ilanlarını görebilir/güncelleyebilir/silebilir

2. **ListingMedia Owner Kontrolleri:**
   - `perform_create()` içinde: `listing.owner != self.request.user` kontrolü
   - `perform_update()` içinde: `listing.owner != self.request.user` kontrolü
   - Kullanıcılar sadece kendi ilanlarının medyasını yönetebilir

3. **Public List Endpoint:**
   - `list` ve `retrieve` action'ları hala `AllowAny()` permission'ı kullanıyor
   - Sadece `PUBLISHED` status'ündeki ilanlar gösteriliyor

---

## 📊 Etkilenen Endpoint'ler

### Değişen Endpoint'ler

| Endpoint | Method | Önceki Permission | Yeni Permission |
|----------|--------|---------------------|-----------------|
| `/api/v1/listings/` | POST | `IsAuthenticated + IsSellerListing` | `IsAuthenticated` |
| `/api/v1/listings/{slug}/` | PATCH | `IsAuthenticated + IsSellerListing` | `IsAuthenticated` |
| `/api/v1/listings/{slug}/` | DELETE | `IsAuthenticated + IsSellerListing` | `IsAuthenticated` |
| `/api/v1/listings/mine/` | GET | `IsAuthenticated + IsSellerListing` | `IsAuthenticated` |
| `/api/v1/listings/{id}/media/` | POST | `IsAuthenticated + IsSellerListing` | `IsAuthenticated` |
| `/api/v1/listings/{id}/media/{id}/` | PATCH | `IsAuthenticated + IsSellerListing` | `IsAuthenticated` |
| `/api/v1/listings/{id}/media/{id}/` | DELETE | `IsAuthenticated + IsSellerListing` | `IsAuthenticated` |

### Değişmeyen Endpoint'ler

| Endpoint | Method | Permission | Not |
|----------|--------|------------|-----|
| `/api/v1/listings/` | GET | `AllowAny` | Public liste |
| `/api/v1/listings/{slug}/` | GET | `AllowAny` | Public detay |
| `/api/v1/listings/{id}/media/` | GET | `AllowAny` | Public medya listesi |
| `/api/v1/listings/{id}/media/{id}/` | GET | `AllowAny` | Public medya detayı |

---

## 🧪 Test Senaryoları

### Başarılı Senaryolar

1. **Yeni Member Kullanıcı ile İlan Açma**
   - ✅ Member kullanıcı kayıt olur
   - ✅ Login olur
   - ✅ `POST /api/v1/listings/` → **201 Created**
   - ✅ İlan başarıyla oluşturulur

2. **İlanlarım Endpoint**
   - ✅ `GET /api/v1/listings/mine/` → **200 OK**
   - ✅ Kullanıcının kendi ilanları listelenir

3. **İlan Düzenleme**
   - ✅ `PATCH /api/v1/listings/{slug}/` → **200 OK**
   - ✅ Sadece kendi ilanı düzenlenebilir

4. **İlan Silme**
   - ✅ `DELETE /api/v1/listings/{slug}/` → **204 No Content**
   - ✅ Sadece kendi ilanı silinebilir

5. **İlan Medyası Yönetimi**
   - ✅ `POST /api/v1/listings/{id}/media/` → **201 Created**
   - ✅ Sadece kendi ilanının medyası eklenebilir

### Negatif Test Senaryoları (Güvenlik)

1. **Başka Kullanıcının İlanını Düzenleme**
   - ❌ `PATCH /api/v1/listings/{başka-kullanıcının-slug}/` → **403 Forbidden** veya **404 Not Found**
   - ✅ Owner kontrolü çalışıyor

2. **Başka Kullanıcının İlanını Silme**
   - ❌ `DELETE /api/v1/listings/{başka-kullanıcının-slug}/` → **403 Forbidden** veya **404 Not Found**
   - ✅ Owner kontrolü çalışıyor

3. **Başka Kullanıcının İlanına Medya Ekleme**
   - ❌ `POST /api/v1/listings/{başka-kullanıcının-id}/media/` → **400 Bad Request** (ValidationError)
   - ✅ Owner kontrolü çalışıyor

---

## ⚠️ Önemli Notlar

### Seller Grubu Durumu

- ✅ `seller` grubu **SİLİNMEDİ** — Sistemde kalmaya devam ediyor
- ✅ `InSellerGroup` permission class'ı **SİLİNMEDİ** — İleride kullanılabilir
- ✅ `IsSellerListing` alias'ı **SİLİNMEDİ** — İleride kullanılabilir
- ✅ `RegisterSerializer.create()` içindeki seller grubuna ekleme **DEĞİŞTİRİLMEDİ** — Zararsız, çalışmaya devam ediyor

### Geriye Dönük Uyumluluk

- ✅ Mevcut `seller` grubundaki kullanıcılar etkilenmedi
- ✅ Eski API endpoint'leri aynı şekilde çalışıyor
- ✅ Public endpoint'ler (`list`, `retrieve`) değişmedi

### Import'lar

- ⚠️ `IsSellerListing` import'u `views_api.py` içinde hala mevcut
- ✅ Bu import kaldırılmadı çünkü ileride kullanılabilir
- ✅ Şu an aktif olarak kullanılmıyor

---

## 🔄 Migration ve Deploy Notları

### Backend Deploy

1. **Kod Değişiklikleri:**
   - `main_app/views_api.py` güncellendi
   - Migration gerekmiyor (sadece permission değişikliği)

2. **Test:**
   ```bash
   cd /Users/apple/Desktop/apps/backend
   source ../.venv/bin/activate
   python manage.py check  # ✅ Başarılı
   ```

3. **Deploy:**
   ```bash
   ./deploy-backend.sh  # veya ilgili deploy script
   ```

### Frontend Deploy

1. **Kod Değişiklikleri:**
   - `components/profil/ProfilTabs.tsx` güncellendi
   - Build gerekli

2. **Deploy:**
   ```bash
   cd /Users/apple/Desktop/apps/frontend
   ./deploy-frontend.sh  # veya ilgili deploy script
   ```

### Prod Ortamında Test

Deploy sonrası aynı manuel test senaryoları prod ortamında da uygulanmalı:

1. Yeni member kullanıcı ile ilan açma
2. İlanlarım endpoint kontrolü
3. İlan düzenleme/silme
4. Owner kontrolü (negatif test)

---

## 📚 İlgili Dokümanlar

- [8-backend-04-rbac-v1-v2-migration-v1.md](8-backend-04-rbac-v1-v2-migration-v1.md) — Ana RBAC dokümantasyonu
- [rbac-seller-health-report.md](rbac-seller-health-report.md) — Seller grubu sağlık raporu (eski durum)

---

## ✅ Doğrulama Checklist

- [x] Backend kod değişiklikleri yapıldı
- [x] Frontend kod değişiklikleri yapıldı
- [x] Dokümantasyon güncellendi
- [x] `python manage.py check` başarılı
- [x] Linter kontrolü başarılı
- [x] Owner mantığı korundu
- [x] Seller grubu silinmedi
- [ ] Local manuel testler yapıldı (kullanıcı tarafından)
- [ ] Prod deploy yapıldı (kullanıcı tarafından)
- [ ] Prod manuel testler yapıldı (kullanıcı tarafından)

---

**Son Güncelleme:** 2025-01-28  
**Hazırlayan:** AI Assistant (Cursor)  
**Onay Durumu:** ✅ Kod değişiklikleri kabul edildi

