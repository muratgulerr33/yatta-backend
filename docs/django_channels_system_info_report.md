# 🛰 Django Channels + Gerçek Zamanlı Mesajlaşma – Sistem Bilgileri Raporu

## 1️⃣ Proje Genel Bilgileri

- Proje Adı: YATTA
- Domain (prod): yatta.com.tr, api.yatta.com.tr (kaynak: 6-backend-project-doc-v1.md)
- Mevcut Ortamlar:
  - [x] Local
  - [ ] Staging
  - [x] Production

### Versiyon Bilgileri
- Python versiyonu: 3.12 (kaynak: .python-version dosyası)
- Django versiyonu: 5.2.7 (kaynak: requirements.txt)
- Django Rest Framework kullanıyor musun?
  - [x] Evet
  - [ ] Hayır
- PostgreSQL versiyonu: BULUNAMADI – MANUEL DOLDUR (DATABASE_URL kullanılıyor, versiyon bilgisi kodda yok)
- Redis kullanıyor musun? 
  - [ ] Evet (detay: host/port/servis)
  - [x] Hayır (ama ekleyebilirim)
- Next.js versiyonu: 16.0.1 (kaynak: package.json)
- Node.js versiyonu: 20 (kaynak: 6-backend-project-doc-v1.md)

---

## 2️⃣ Server & Deployment (ASGI için kritik kısım)

### Sunucu Bilgisi
- Sunucu sağlayıcısı: Kamatera Cloud (kaynak: 6-backend-project-doc-v1.md)
- İşletim sistemi: Ubuntu 24.04 (kaynak: 6-backend-project-doc-v1.md)
- Çalışma şekli:
  - [ ] Docker
  - [x] Direkt Python venv
  - [ ] Başka (açıkla):

### Uygulama Sunucusu (Backend)
Şu an Django'yu ne ile çalıştırıyorsun?

- [x] gunicorn + Nginx (sadece WSGI)
- [ ] daphne
- [ ] uvicorn
- [ ] uvicorn + gunicorn hybrid
- [ ] emin değilim (kullandığın komutu yaz: `...`)

**Detay:** `yatta-backend.service` dosyasından: `gunicorn core.wsgi:application --bind 0.0.0.0:8000` (kaynak: yatta-backend.service.updated)

### Nginx / Reverse Proxy

- Nginx kullanıyor musun?
  - [x] Evet
  - [ ] Hayır
- HTTPS var mı? (Let's Encrypt vs)
  - [x] Evet
  - [ ] Hayır
- Nginx config dosyasını paylaşabilir misin?
  - [x] Evet (ileride snippet atarım)
  - [ ] Hayır (şimdilik yok / erişemiyorum)

**Detay:** Let's Encrypt ile SSL sertifikası kullanılıyor, otomatik yenileme aktif (kaynak: 6-backend-project-doc-v1.md)

---

## 3️⃣ Django Yapısı (Backend Mimarisi)

### Uygulama (App) Listesi

- `accounts` / `users`: accounts app mevcut - RBAC V2 rol sistemi (Role, UserRole modelleri) içeriyor
- `profiles`: Profil modelleri `main_app` içinde (PartnerProfile, MemberProfile)
- `chat` / `messages` var mı?: Şu an yok
- `core` / `common`: core app mevcut - settings, urls, authentication, permissions içeriyor
- Diğerleri: 
  - `main_app`: Listing, Booking, Product, PartnerProfile, MemberProfile modelleri
  - `ai`: AI ile ilgili app (detaylar incelenmedi)
  - `rest_framework`: Django REST Framework
  - `corsheaders`: CORS middleware
  - `rest_framework_simplejwt`: JWT authentication

### Settings Yapısı
- `settings.py` tek dosya mı, yoksa `settings/base.py`, `settings/prod.py` gibi bölünmüş mü?
  - [x] Tek dosya
  - [ ] Çoklu ortam (`base`, `local`, `prod` vs.)

**Detay:** `core/settings.py` tek dosya olarak yapılandırılmış, `.env` dosyası ile ortam değişkenleri yönetiliyor.

- `INSTALLED_APPS` içinde şu var mı:
  - `rest_framework`: [x] Evet [ ] Hayır
  - `corsheaders`: [x] Evet [ ] Hayır
  - `channels`: [x] Henüz yok (eklensin) / [ ] Var
  - `channels_redis`: [x] Henüz yok (eklensin) / [ ] Var

- Şu an proje:
  - [x] Sadece `wsgi.py` kullanıyor
  - [ ] `asgi.py` dosyası var ve aktif

**Not:** `asgi.py` dosyası mevcut ama sadece default `get_asgi_application()` içeriyor, Channels entegrasyonu yok.

- `asgi.py` içeriği (özet):
  ```python
  """
  ASGI config for core project.
  """
  import os
  from django.core.asgi import get_asgi_application

  os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
  application = get_asgi_application()
  ```

---

## 4️⃣ Kullanıcı & Üyelik Sistemi (Mesajlaşma için kritik)

### User Modeli

* Kullanıcı modeli:

  * [x] Django default `auth.User`
  * [ ] CustomUser (hangi app'te: `...`)

**Detay:** `settings.py` dosyasında `AUTH_USER_MODEL` ayarı yok, bu yüzden Django'nun varsayılan `django.contrib.auth.models.User` modeli kullanılıyor.

* Üyelik / Member sistemi var mı?

  * Evet - RBAC V2 sistemi aktif:
    - `Role` modeli: `admin`, `partner`, `member`, `integration` rolleri
    - `UserRole` modeli: User ile Role arasında OneToOneField ilişkisi
    - `auth.Group`: `seller` grubu (satılık ilan yetkisi için)
  * Profile modelleri:
    - `PartnerProfile`: Partner rolündeki kullanıcılar için işletme profili
    - `MemberProfile`: Member rolündeki kullanıcılar için profil bilgileri

```python
# User Model (Django default)
# django.contrib.auth.models.User
# Alanlar: username, email, first_name, last_name, is_active, is_staff, is_superuser, date_joined

# Role Modeli (accounts/models.py)
class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)   # görünen ad (TR)
    slug = models.SlugField(max_length=50, unique=True)   # sabit anahtar (EN)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

# UserRole Modeli (accounts/models.py)
class UserRole(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="role_link"
    )
    role = models.ForeignKey(
        Role, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="user_links"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

# PartnerProfile Modeli (main_app/models.py)
class PartnerProfile(TimeStampedModel):
    """Partner olan kullanıcının işletme profili"""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="partner_profile",
    )
    business_name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    city = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    address = models.TextField(blank=True)
    sector = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    description = models.TextField(blank=True)
    profile_image = models.CharField(max_length=255, blank=True)

# MemberProfile Modeli (main_app/models.py)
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
```

---

## 📝 Ek Notlar

### Authentication Sistemi
- **JWT Authentication:** Cookie tabanlı JWT authentication aktif
- **Authentication Class:** `core.authentication.CookieJWTAuthentication` (HttpOnly cookie'den token okur)
- **Fallback:** `rest_framework_simplejwt.authentication.JWTAuthentication` (header'dan token okur)

### Database
- **Engine:** PostgreSQL (DATABASE_URL environment variable ile yapılandırılmış)
- **Connection Pooling:** dj_database_url ile connection pooling aktif (conn_max_age=600)
- **Fallback:** SQLite (development için)

### CORS & Security
- **CORS:** `django-cors-headers` aktif, `CORS_ALLOW_CREDENTIALS = True`
- **CSRF:** `CSRF_TRUSTED_ORIGINS` yapılandırılmış
- **SSL:** Let's Encrypt ile HTTPS aktif

### Deployment
- **Backend Servis:** `yatta-backend.service` (systemd)
- **Frontend Servis:** `yatta-next.service` (systemd)
- **CI/CD:** GitHub push → Flask Webhook → webhook.sh → git pull → npm ci → npm run build → systemctl restart

---

## ✅ Rapor Özeti

Bu rapor, YATTA projesinin mevcut mimarisini Django Channels + gerçek zamanlı mesajlaşma entegrasyonu için analiz etmektedir.

**Önemli Bulgular:**
1. Proje şu anda **sadece WSGI** (gunicorn) kullanıyor, ASGI entegrasyonu yok
2. **Redis** henüz kurulu değil, Channels için gerekli olacak
3. **channels** ve **channels_redis** paketleri henüz yüklenmemiş
4. **Chat/messages app** henüz mevcut değil
5. **User modeli** Django default, custom değil
6. **RBAC V2** sistemi aktif, rol tabanlı yetkilendirme mevcut
7. **Profile modelleri** (PartnerProfile, MemberProfile) mevcut ve User ile OneToOneField ilişkisi var

**Sonraki Adımlar (Channels entegrasyonu için):**
1. Redis kurulumu ve yapılandırması
2. `channels` ve `channels_redis` paketlerinin yüklenmesi
3. `asgi.py` dosyasının Channels için güncellenmesi
4. `settings.py` içinde `CHANNEL_LAYERS` yapılandırması
5. Chat/messages app'inin oluşturulması
6. WebSocket routing yapılandırması
7. Gunicorn yerine Daphne veya Uvicorn'a geçiş (veya hybrid yapı)

---

**Rapor Tarihi:** 2025-12-07  
**Hazırlayan:** Otomatik Analiz Sistemi  
**Kaynak Dokümantasyon:** 
- `6-backend-project-doc-v1.md`
- `1-frontend-project-doc-v1.md`
- Proje kod dosyaları (settings.py, models.py, asgi.py, wsgi.py, requirements.txt, package.json)
