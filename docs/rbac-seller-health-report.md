# RBAC & Seller Sağlık Raporu (Local, 2025-01-28)

## Özet

Bu rapor, RBAC V2 ve `seller` grubunun sistemde nasıl çalıştığını uçtan uca analiz etmek için hazırlanmıştır. Analiz sonucunda şu bulgular tespit edilmiştir:

1. **Roller dokümana uygun:** `admin`, `member`, `partner`, `integration` rolleri tanımlı ve aktif.
2. **Seller grubu mevcut:** Veritabanında `seller` grubu tanımlı (id=1).
3. **Member kayıtları seller grubuna otomatik ekleniyor:** `RegisterSerializer.create()` metodunda yeni member kayıtları otomatik olarak `seller` grubuna ekleniyor.
4. **Partner kayıtları için otomatik seller grubu ekleme YOK:** `RegisterSerializer` sadece member kayıtları için çalışıyor, partner kayıtları için ayrı bir serializer veya otomatik seller grubu ekleme mekanizması bulunmuyor.
5. **ListingViewSet permission yapısı doğru:** Listing CRUD işlemleri için `IsSellerListing` (yani `InSellerGroup`) permission'ı kullanılıyor, bu da sadece seller grubundaki kullanıcıların ilan açabileceği anlamına geliyor.

---

## Roller ve Gruplar

### Mevcut Roller

Veritabanı dump dosyasından (`10-backend-db-dump-2025-11-12.sql`) ve kod analizinden çıkarılan aktif roller:

| Slug | İsim | Durum | Açıklama |
|------|------|-------|----------|
| `admin` | Yönetici | Aktif | Sistem yönetimi (tüm listing + booking + RBAC) |
| `member` | Üye (Müşteri) | Aktif | Rezervasyon yapar; gerekirse ilan da açabilir |
| `partner` | Partner (Satıcı) | Aktif | Takvimli / rezervasyonlu hizmet sahibi (işletme) |
| `integration` | Servis Hesabı (Entegrasyon) | Aktif | Servis / sistem hesabı, sadece API erişimi |

**Kaynak:** `accounts/models.py` - `Role` modeli, `accounts_role` tablosu

### Seller Grubu

**Durum:** ✅ Mevcut

- **Grup Adı:** `seller`
- **Veritabanı ID:** 1 (SQL dump'tan)
- **Amaç:** Satılık ilan açma/düzenleme/silme yetkisi veren grup

**Doküman Hedefi vs Gerçek Durum:**

Dokümanlarda (`8-backend-04-rbac-v1-v2-migration-v1.md`) belirtilen hedef:
> "Yeni açılan `member` hesapları otomatik olarak `seller` grubuna dahil edilir. Bu sayede member kullanıcılar kayıt olduktan hemen sonra satılık ilan açabilirler. Bu davranış `accounts/serializers.py` içindeki `RegisterSerializer.create()` metodunda uygulanmaktadır."

**Gerçek Durum:** ✅ Kod analizi bu hedefi doğruluyor. `RegisterSerializer.create()` metodunda (satır 50-57) yeni member kayıtları otomatik olarak `seller` grubuna ekleniyor.

**Seller Grubunun Permission'ları:**

SQL dump dosyasında `auth_group_permissions` tablosunda seller grubuna atanmış permission'lar görünmüyor (tablo boş). Ancak bu, Django'nun permission sistemi ile DRF permission class'ları arasındaki farktan kaynaklanıyor olabilir. DRF tarafında `InSellerGroup` permission class'ı sadece grubun varlığını kontrol ediyor, Django permission'larını kullanmıyor.

**Kod Referansı:** `core/permissions.py` - `InSellerGroup` sınıfı:
```python
class InSellerGroup(IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.user.groups.filter(name='seller').exists()
```

---

## Kayıt Akışı (member / partner)

### Member Kayıt Akışı

**Dosya:** `accounts/serializers.py` - `RegisterSerializer.create()`

**Rol Ataması:**
- ✅ `Role.slug == 'member'` atanıyor (satır 42-48)
- Kod: Member rolü bulunuyor veya oluşturuluyor, sonra `UserRole` kaydı oluşturuluyor.

**Grup Ataması:**
- ✅ Kullanıcı otomatik olarak `seller` grubuna ekleniyor (satır 50-57)
- Kod: `seller` grubu bulunuyor veya oluşturuluyor, sonra `user.groups.add(seller_group)` ile ekleniyor.

**Kod Özeti:**
```python
# Member rolünü ata
member_role = Role.objects.get(slug='member')
UserRole.objects.create(user=user, role=member_role)

# Seller grubuna ekle
seller_group = Group.objects.get(name='seller')
user.groups.add(seller_group)
```

**Sonuç:** ✅ Member kayıtları için otomatik seller grubu ekleme **ÇALIŞIYOR**.

### Partner Kayıt Akışı

**Dosya:** `accounts/serializers.py` - `RegisterSerializer`

**Tespit:** ⚠️ **SORUN TESPİT EDİLDİ**

- `RegisterSerializer` sadece member kayıtları için tasarlanmış görünüyor.
- Partner kayıtları için ayrı bir serializer veya kayıt endpoint'i bulunamadı.
- `accounts/views.py` dosyasında sadece `register_view` var ve bu `RegisterSerializer` kullanıyor.

**Rol Ataması:**
- ❓ Partner kayıtları için otomatik rol atama mekanizması **BULUNAMADI**.
- SQL dump'ta partner rolüne sahip kullanıcılar var (user_id=2, 4, 5), ancak bunların nasıl oluşturulduğu belirsiz.

**Grup Ataması:**
- ❌ Partner kayıtları için otomatik seller grubu ekleme **YOK**.
- Dokümanlarda partner'ların da seller grubuna eklenmesi gerektiği belirtilmiyor, ancak mantıken partner'ların da ilan açabilmesi gerekir.

**Sonuç:** ⚠️ Partner kayıtları için **eksik/çelişkili durum** tespit edildi.

---

## Listing CRUD İzin Modeli

### ListingViewSet Permission Yapısı

**Dosya:** `main_app/views_api.py` - `ListingViewSet`

**Class-Level Permission:**
- `get_permissions()` metodu ile action bazlı permission kontrolü yapılıyor.

**Action Bazlı Permission'lar:**

1. **List & Retrieve (Okuma):**
   - Permission: `AllowAny()` (herkese açık)
   - Queryset: Sadece `status=PUBLISHED` olan ilanlar gösteriliyor.

2. **Create, Update, Partial Update, Destroy (Mutasyonlar):**
   - Permission: `[IsAuthenticated(), IsSellerListing()]`
   - `IsSellerListing` = `InSellerGroup` (alias)
   - **Anlamı:** Sadece `seller` grubundaki kullanıcılar ilan açabilir/düzenleyebilir/silebilir.

**Kod Referansı:**
```python
def get_permissions(self):
    if self.action in ("list", "retrieve"):
        return [AllowAny()]
    return [IsAuthenticated(), IsSellerListing()]
```

**Queryset Filtreleme:**

- **List/Retrieve:** Public ilanlar (status=PUBLISHED) + filtreleme parametreleri
- **Mutasyonlar:** Sadece kendi ilanları (`owner=self.request.user`)

**Kod Referansı:**
```python
def get_queryset(self):
    # ...
    # Mutasyonlarda sadece KENDİ ilanları
    if self.request.user.is_authenticated:
        return qs.filter(owner=self.request.user)
    return qs.none()
```

**Perform Create:**
- `perform_create()` metodunda `owner=self.request.user` ve `status=ListingStatus.DRAFT` otomatik atanıyor.

**Mine Action:**
- Custom action: `/api/v1/listings/mine/`
- Permission: `[IsAuthenticated, IsSellerListing]`
- Queryset: Sadece kullanıcının kendi ilanları

### Kim Ne Yapabiliyor?

| İşlem | Permission Gereksinimi | Queryset Filtresi |
|-------|----------------------|-------------------|
| **List (Görüntüleme)** | `AllowAny` | `status=PUBLISHED` |
| **Retrieve (Detay)** | `AllowAny` | `status=PUBLISHED` |
| **Create (Oluşturma)** | `IsAuthenticated` + `InSellerGroup` | - |
| **Update (Güncelleme)** | `IsAuthenticated` + `InSellerGroup` | `owner=request.user` |
| **Partial Update** | `IsAuthenticated` + `InSellerGroup` | `owner=request.user` |
| **Destroy (Silme)** | `IsAuthenticated` + `InSellerGroup` | `owner=request.user` |
| **Mine (Kendi İlanlarım)** | `IsAuthenticated` + `InSellerGroup` | `owner=request.user` |

### "Tüm Member'lar Otomatik İlan Verebilir" Beklentisiyle Uyumluluk

**Doküman Beklentisi:**
> "Yeni açılan `member` hesapları otomatik olarak `seller` grubuna dahil edilir."

**Gerçek Durum:**
- ✅ Member kayıtları otomatik olarak seller grubuna ekleniyor.
- ✅ ListingViewSet sadece seller grubundaki kullanıcılara izin veriyor.
- ✅ Bu yapı doküman beklentisiyle **UYUMLU**.

**Ancak:**
- ⚠️ Partner kayıtları için otomatik seller grubu ekleme yok.
- ⚠️ Eğer partner'ların da ilan açabilmesi bekleniyorsa, bu bir **SORUN**.

---

## Sorunlar

### 1. Partner Kayıtları İçin Otomatik Seller Grubu Ekleme Yok

**Sorun:**
- `RegisterSerializer` sadece member kayıtları için çalışıyor.
- Partner kayıtları için ayrı bir serializer veya otomatik seller grubu ekleme mekanizması bulunmuyor.
- Partner'ların da ilan açabilmesi için seller grubunda olmaları gerekiyor, ancak kayıt sırasında otomatik eklenmiyorlar.

**Etki:**
- Yeni partner kayıtları ilan açmaya çalıştığında `InSellerGroup` permission kontrolü başarısız olur ve 401 hatası alırlar.

**Kod Referansı:**
- `accounts/serializers.py` - `RegisterSerializer.create()` (sadece member için seller grubu ekleniyor)
- `main_app/views_api.py` - `ListingViewSet.get_permissions()` (seller grubu şart)

### 2. Partner Kayıt Endpoint'i Belirsiz

**Sorun:**
- Partner kayıtları için ayrı bir endpoint veya serializer bulunamadı.
- SQL dump'ta partner rolüne sahip kullanıcılar var, ancak bunların nasıl oluşturulduğu belirsiz (muhtemelen admin panelinden manuel oluşturulmuş).

**Etki:**
- Partner kayıt akışı net değil.
- Frontend'de partner kayıt formu varsa, backend'de karşılığı olmayabilir.

### 3. Seller Grubunun Django Permission'ları Atanmamış

**Sorun:**
- SQL dump'ta `auth_group_permissions` tablosunda seller grubuna atanmış permission'lar yok.
- Ancak bu bir sorun olmayabilir çünkü DRF `InSellerGroup` permission class'ı Django permission'larını kullanmıyor, sadece grubun varlığını kontrol ediyor.

**Etki:**
- Şu an için bir sorun yok, ancak gelecekte Django admin panelinde permission kontrolü yapılırsa sorun olabilir.

### 4. 401 Problemleri İçin RBAC Kaynaklı İhtimaller

**Muhtemel Senaryolar:**

1. **Yeni Partner Kaydı:**
   - Partner kayıt olduğunda seller grubuna eklenmiyorsa → İlan açmaya çalıştığında 401 hatası alır.

2. **Eski Kullanıcılar:**
   - RBAC V2 migration'ından önce oluşturulmuş kullanıcılar seller grubunda olmayabilir.
   - Bu kullanıcılar ilan açmaya çalıştığında 401 hatası alırlar.

3. **Favoriler / İlanlarım Endpoint'leri:**
   - `FavoriteViewSet`: `IsAuthenticated` permission'ı kullanıyor, seller grubu şart değil → ✅ Sorun yok.
   - `ListingViewSet.mine`: `IsAuthenticated` + `IsSellerListing` şart → Seller grubunda olmayan kullanıcılar 401 alır.

**Kod Referansı:**
- `main_app/views_api.py` - `FavoriteViewSet` (satır 244-254)
- `main_app/views_api.py` - `ListingViewSet.mine` (satır 93-98)

---

## Önerilen Çözümler (Şimdilik SADECE ÖNERİ)

### 1. Partner Kayıtları İçin Otomatik Seller Grubu Ekleme

**Öneri:**
`RegisterSerializer.create()` metodunu güncelleyerek, partner kayıtları için de seller grubuna otomatik ekleme yapılmalı.

**Pseudo-kod:**
```python
def create(self, validated_data):
    # ... kullanıcı oluşturma ...
    
    # Rol atama (member veya partner)
    role_slug = validated_data.get('role', 'member')  # veya başka bir alan
    role = Role.objects.get(slug=role_slug)
    UserRole.objects.create(user=user, role=role)
    
    # Seller grubuna ekle (hem member hem partner için)
    if role_slug in ('member', 'partner'):
        seller_group = Group.objects.get(name='seller')
        user.groups.add(seller_group)
    
    return user
```

**Alternatif:**
Partner kayıtları için ayrı bir serializer (`PartnerRegisterSerializer`) oluşturulabilir ve bu serializer'da da seller grubuna ekleme yapılabilir.

### 2. Partner Kayıt Endpoint'i Ekleme

**Öneri:**
Partner kayıtları için ayrı bir endpoint (`/api/v1/accounts/register-partner/`) oluşturulabilir veya mevcut `register_view` endpoint'ine `role` parametresi eklenebilir.

**Pseudo-kod:**
```python
@api_view(['POST'])
@permission_classes([AllowAny])
def register_view(request):
    role = request.data.get('role', 'member')  # default: member
    serializer = RegisterSerializer(data={**request.data, 'role': role})
    # ...
```

### 3. Seller Grubuna Django Permission'ları Atama

**Öneri:**
`seed_roles` komutuna seller grubuna Listing CRUD permission'larını atama eklenebilir.

**Pseudo-kod:**
```python
# seed_roles.py içinde
from django.contrib.contenttypes.models import ContentType
from django.contrib.auth.models import Permission

seller_group = Group.objects.get(name='seller')
listing_ct = ContentType.objects.get(app_label='main_app', model='listing')
listing_perms = Permission.objects.filter(content_type=listing_ct, codename__in=['add_listing', 'change_listing', 'delete_listing'])
seller_group.permissions.add(*listing_perms)
```

### 4. Eski Kullanıcılar İçin Migration Script

**Öneri:**
RBAC V2 migration'ından önce oluşturulmuş member/partner kullanıcılarını seller grubuna eklemek için bir migration script oluşturulabilir.

**Pseudo-kod:**
```python
# management/commands/add_seller_group_to_existing_users.py
from accounts.models import User, UserRole
from django.contrib.auth.models import Group

seller_group = Group.objects.get(name='seller')
member_role = Role.objects.get(slug='member')
partner_role = Role.objects.get(slug='partner')

# Member kullanıcıları seller grubuna ekle
member_users = User.objects.filter(role_link__role=member_role).exclude(groups=seller_group)
for user in member_users:
    user.groups.add(seller_group)

# Partner kullanıcıları seller grubuna ekle
partner_users = User.objects.filter(role_link__role=partner_role).exclude(groups=seller_group)
for user in partner_users:
    user.groups.add(seller_group)
```

### 5. ListingViewSet Permission'ını Esnetme (Alternatif Çözüm)

**Not:** Bu öneri doküman beklentisiyle çelişiyor, ancak alternatif olarak düşünülebilir.

**Öneri:**
`ListingViewSet` permission'ını `IsMember OR InSellerGroup` yapmak yerine (ki bu doküman beklentisiyle çelişir), member/partner kayıt olurken seller grubunu vermek daha doğru. Ancak eğer bu yapılamazsa, permission'ı esnetmek bir alternatif olabilir.

**Pseudo-kod:**
```python
from rest_framework.permissions import OR

def get_permissions(self):
    if self.action in ("list", "retrieve"):
        return [AllowAny()]
    # Alternatif: IsMember OR InSellerGroup (doküman beklentisiyle çelişir)
    return [IsAuthenticated(), OR(IsMember(), InSellerGroup())]
```

**Uyarı:** Bu çözüm doküman beklentisiyle çelişir, çünkü doküman "seller grubuna otomatik ekleme" yaklaşımını öneriyor.

---

## Sonuç

RBAC V2 ve seller grubu yapısı genel olarak dokümanlara uygun çalışıyor. Ancak partner kayıtları için otomatik seller grubu ekleme eksikliği tespit edildi. Bu eksiklik, yeni partner kayıtlarının ilan açmaya çalıştığında 401 hatası almasına neden olabilir.

**Öncelikli Çözüm:**
1. Partner kayıtları için otomatik seller grubu ekleme mekanizması eklenmeli.
2. Eski kullanıcılar için seller grubuna ekleme migration script'i çalıştırılmalı.

**Rapor Tarihi:** 2025-01-28  
**Analiz Kapsamı:** RBAC V2, seller grubu, Listing CRUD izinleri, kayıt akışları  
**Kod Değişikliği:** Yapılmadı (sadece analiz)

