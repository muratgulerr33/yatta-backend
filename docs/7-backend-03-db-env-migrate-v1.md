# Backend — DB, .env ve Migration

## Amaç
Backend için **.env şablonu**, **migrate/collectstatic** komutları, **servis** ve **sağlık testi** adımlarını tek dosyada toplamak.

> **Sürümler:** Python 3.12 · Django 5.2.7 · Gunicorn · PostgreSQL  
> **Servis:** `yatta-backend.service` (127.0.0.1:8000)  
> **Domain:** `api.yatta.com.tr`

---

## 1) .env Şablonu (PROD)

> Gizli değerleri doldur (parola/anahtar paylaşma yok). Liste virgül ile ayrılır.

```dotenv
# Django
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=CHANGE_ME_STRONG_SECRET
ALLOWED_HOSTS=yatta.com.tr,api.yatta.com.tr,127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS=https://yatta.com.tr,https://api.yatta.com.tr
CORS_ALLOWED_ORIGINS=https://yatta.com.tr
CORS_ALLOW_CREDENTIALS=True
USE_X_FORWARDED_HOST=True
SECURE_PROXY_SSL_HEADER=HTTP_X_FORWARDED_PROTO,https

# Cookie JWT Authentication (Güncel 2025-12-03)
JWT_SECRET_KEY=CHANGE_ME_JWT_SECRET_KEY
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_LIFETIME=86400
JWT_REFRESH_TOKEN_LIFETIME=604800

# Email Setup (Güncel 2025-11-26)
# NOT: Şifre güvenlik nedeniyle düzenli olarak değiştirilmelidir
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=mail.yatta.com.tr
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=destek@yatta.com.tr
EMAIL_HOST_PASSWORD=Yatta1096.
DEFAULT_FROM_EMAIL=destek@yatta.com.tr

# Statik/Medya
STATIC_ROOT=/home/yatta/apps/backend/staticfiles
MEDIA_ROOT=/home/yatta/apps/backend/media

# Veritabanı (ikiden birini kullan)
# 1) Tek satır URL
DATABASE_URL=postgres://yatta:CHANGE_ME@127.0.0.1:5432/yatta

# 2) Ayrı alanlar
POSTGRES_DB=yatta
POSTGRES_USER=yatta
POSTGRES_PASSWORD=CHANGE_ME
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
```

> Konum: `/home/yatta/apps/backend/.env` (sunucuda) — **UTF‑8**.

**Not (LOCAL):** Gerekirse `DJANGO_DEBUG=True`, `ALLOWED_HOSTS=127.0.0.1,localhost` yeterli.

---

## 2) Migrate & Static (Komutlar)

```bash
# Sanal ortamı aç ve proje dizinine geç
cd /home/yatta/apps/backend
source .venv/bin/activate

# (Gerekirse) bağımlılıkları yükle
pip install -r requirements.txt

# Sağlık: temel kontrol
python manage.py check

# Veritabanı işlemleri
python manage.py migrate && python manage.py collectstatic --noinput
```

**Beklenen Çıktı:** `System check identified no issues`, migrations uygulandı, statikler kopyalandı.

### Yeni Migration'lar (Güncel 2025-12-01)

**Migration: `0010_alter_listing_engine_info_note.py`**
- **Amaç:** `Listing.engine_info_note` alanını opsiyonel yapmak (null=True, blank=True)
- **Komut:**
```bash
python manage.py migrate main_app 0010
```

**Beklenen Çıktı:**
```
Running migrations:
  Applying main_app.0010_alter_listing_engine_info_note... OK
```

**Not:** Bu migration, `engine_info_note` alanının null değer alabilmesini sağlar. Mevcut kayıtlar etkilenmez.

---

## 3) Veritabanı Karşılaştırma Scripti (Kasım 2025)

**Amaç:** İki veritabanı arasındaki farkları (tablolar, kolonlar, indeksler) karşılaştırmak için kullanılır. Özellikle local ve production veritabanları arasındaki schema farklarını tespit etmek için yararlıdır.

**Dosya:** `backend/main_app/management/commands/compare_databases.py`

**Kullanım:**
```bash
# Sanal ortamı aç ve proje dizinine geç
cd /home/yatta/apps/backend
source .venv/bin/activate

# Veritabanı karşılaştırma scriptini çalıştır
python manage.py compare_databases --source-db default --target-db default
```

**Parametreler:**
- `--source-db`: Kaynak veritabanı (settings.py'daki database key)
- `--target-db`: Hedef veritabanı (settings.py'daki database key)
- `--verbose`: Detaylı çıktı için

**Beklenen Çıktı:**
- Tablo farkları (eksik/fazla tablolar)
- Kolon farkları (eksik/fazla kolonlar, tip farkları)
- İndeks farkları (eksik/fazla indeksler)
- Foreign key farkları

**Not:** Bu script, migration'ların doğru uygulanıp uygulanmadığını kontrol etmek veya iki ortam arasındaki schema farklarını görmek için kullanılır.

---

## 4) RBAC V2 Setup (Kasım 2025)

**RBAC V2 Migration ve Seed:**

```bash
# RBAC V2 rolleri oluştur/güncelle
python3 manage.py seed_roles

# Eski V1 rollerini taşı ve temizle (idempotent)
python3 manage.py cleanup_roles_v2
```

**Beklenen Çıktı:**
```
RBAC V2 seeded successfully:
  Roles: created=X, updated=Y, deactivated=Z
  Groups: created=1, updated=0

Taşındı: {'buyer': X, 'seller_booking': Y, 'seller_listing': Z} | Silinen roller: ['seller_listing', 'seller_booking', 'buyer']
```

**Doğrulama:**
```bash
# Aktif rolleri kontrol et
python3 manage.py shell -c "from accounts.models import Role; print(sorted(Role.objects.filter(is_active=True).values_list('slug', flat=True)))"

# Beklenen: ['admin', 'integration', 'member', 'partner']

# Kullanıcı rol ve grup kontrolü
python3 manage.py shell -c "from django.contrib.auth import get_user_model; U=get_user_model(); u=U.objects.first(); print('user=', u.username, 'role=', getattr(getattr(getattr(u,'role_link',None),'role',None),'slug',None)); print('groups=', list(u.groups.values_list('name', flat=True)))"
```

---

## 5) Servis Yönetimi (Gunicorn)

```bash
# Servisi yeniden başlat ve logları kontrol et
sudo systemctl restart yatta-backend
sudo systemctl status yatta-backend
journalctl -u yatta-backend -n 100 --no-pager
```

**Beklenen:** `active (running)`.

---

## 6) Sağlık Testi

### Temel Health Check

```bash
# Health endpoint
curl -s https://api.yatta.com.tr/health/ping
```

**Beklenen:** `{ "ok": true, "status": "healthy" }`.

### RBAC V2 Sağlık Testi (Kasım 2025)

**RBAC V2 Roller ve Gruplar Kontrolü:**

```bash
# 1. Aktif rolleri kontrol et
python3 manage.py shell -c "from accounts.models import Role; roles = sorted(Role.objects.filter(is_active=True).values_list('slug', flat=True)); print('Aktif roller:', roles); assert set(roles) == {'admin', 'integration', 'member', 'partner'}, f'Beklenmeyen roller: {roles}'"

# 2. Seller grubunu kontrol et
python3 manage.py shell -c "from django.contrib.auth.models import Group; seller_group = Group.objects.filter(name='seller').first(); print('Seller grubu:', 'Var' if seller_group else 'YOK'); assert seller_group is not None, 'Seller grubu bulunamadı'"

# 3. Eski V1 rollerinin silindiğini kontrol et
python3 manage.py shell -c "from accounts.models import Role; old_roles = Role.objects.filter(slug__in=['buyer', 'seller_booking', 'seller_listing']); print('Eski roller:', list(old_roles.values_list('slug', flat=True))); assert old_roles.count() == 0, 'Eski roller hala mevcut'"

# 4. UserRole'lerin doğru rollere taşındığını kontrol et
python3 manage.py shell -c "from accounts.models import UserRole; invalid = UserRole.objects.filter(role__slug__in=['buyer', 'seller_booking', 'seller_listing']); print('Geçersiz UserRole:', invalid.count()); assert invalid.count() == 0, 'Bazı UserRole kayıtları eski rollere bağlı'"

# 5. Seller grubundaki kullanıcıların sadece member veya partner rolüne sahip olduğunu kontrol et
python3 manage.py shell -c "from django.contrib.auth import get_user_model; from django.contrib.auth.models import Group; User = get_user_model(); seller_group = Group.objects.get(name='seller'); users = User.objects.filter(groups=seller_group).select_related('role_link__role'); invalid = [u.username for u in users if getattr(getattr(getattr(u, 'role_link', None), 'role', None), 'slug', None) not in ('member','partner')]; assert not invalid, f'Seller grubunda olup member/partner olmayan kullanıcılar var: {invalid}'"
```

**Beklenen Çıktılar:**
- Aktif roller: `['admin', 'integration', 'member', 'partner']`
- Seller grubu: `Var`
- Eski roller: `[]`
- Geçersiz UserRole: `0`
- Seller grubundaki kullanıcılar: `role=member` **veya** `role=partner`, `in_seller=True`

**Hızlı Test (Tek Komut):**
```bash
# Tüm RBAC V2 kontrollerini tek seferde çalıştır
python3 manage.py shell << 'EOF'
from accounts.models import Role, UserRole
from django.contrib.auth.models import Group
from django.contrib.auth import get_user_model

# 1. Aktif roller
roles = sorted(Role.objects.filter(is_active=True).values_list('slug', flat=True))
assert set(roles) == {'admin', 'integration', 'member', 'partner'}, f'Beklenmeyen roller: {roles}'
print(f'✅ Aktif roller: {roles}')

# 2. Seller grubu
seller_group = Group.objects.filter(name='seller').first()
assert seller_group is not None, 'Seller grubu bulunamadı'
print(f'✅ Seller grubu: Var')

# 3. Eski roller silindi
old_roles = Role.objects.filter(slug__in=['buyer', 'seller_booking', 'seller_listing'])
assert old_roles.count() == 0, 'Eski roller hala mevcut'
print(f'✅ Eski roller temizlendi')

# 4. UserRole kontrolü
invalid = UserRole.objects.filter(role__slug__in=['buyer', 'seller_booking', 'seller_listing'])
assert invalid.count() == 0, 'Bazı UserRole kayıtları eski rollere bağlı'
print(f'✅ UserRole kayıtları doğru rollere taşındı')

# 5. Seller grubu + member/partner rolü kontrolü
U = get_user_model()
sellers = U.objects.filter(groups__name='seller')
for u in sellers[:3]:
    role_slug = getattr(getattr(getattr(u, 'role_link', None), 'role', None), 'slug', None)
    assert role_slug in ('member', 'partner'), f'{u.username} seller grubunda ama rolü member/partner değil: {role_slug}'
    print(f'✅ {u.username}: role={role_slug}, in_seller=True')

print('\n🎉 RBAC V2 sağlık testi başarılı!')
EOF
```

---

## 7) Hata & Çözüm (Kısa)

- **DB bağlantı hatası:** `DATABASE_URL` / `POSTGRES_*` değerlerini ve PostgreSQL servisini kontrol et.  
- **`psycopg`/bağımlılık hatası:** `pip install -r requirements.txt` ve Python 3.12 doğrula.  
- **`collectstatic` izinleri:** `STATIC_ROOT` dizin izinlerini kontrol et (`mkdir -p` + sahiplik).  
- **`ALLOWED_HOSTS`/CSRF:** Domainler ekli mi? `CSRF_TRUSTED_ORIGINS` https ile yazılmalı.
- **RBAC V2 hatası:** `seed_roles` ve `cleanup_roles_v2` komutlarının sırasıyla çalıştırıldığından emin ol.
- **FOREIGN KEY constraint failed:** `cleanup_roles_v2` komutunu çalıştırmadan önce tüm UserRole kayıtlarının taşındığından emin ol.

---

## 8) Checklist

- [ ] `.env` yerinde ve dolu (PROD)  
- [ ] Cookie JWT ayarları `.env` dosyasına eklendi (`CORS_ALLOW_CREDENTIALS=True`, `JWT_SECRET_KEY`, vb.)
- [ ] Email ayarları `.env` dosyasına eklendi (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`)
- [ ] `python manage.py check` sorunsuz  
- [ ] `migrate` ve `collectstatic` başarılı  
- [ ] Migration `0010_alter_listing_engine_info_note` uygulandı (varsa)
- [ ] `python3 manage.py seed_roles` başarılı  
- [ ] `python3 manage.py cleanup_roles_v2` başarılı  
- [ ] RBAC V2 sağlık testi geçti  
- [ ] `yatta-backend` **active (running)**  
- [ ] `/health/ping` → **healthy**

---

**Son Güncelleme:** 03 Aralık 2025 — Cookie JWT authentication sistemi tamamlandı. Frontend'de `credentials: "include"` eklendi.

