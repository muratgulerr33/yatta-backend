# CHECKPOINT-3: Prod ASGI Server + Nginx WebSocket Proxy
**Tarih:** 2025-01-XX  
**Durum:** 🔄 UYGULANACAK

---

## Amaç

Gunicorn (WSGI) HTTP trafiğini taşımaya devam ederken, WebSocket trafiğini ASGI sunucuya yönlendirmek. Bu sayede:
- HTTP istekleri: `api.yatta.com.tr` → Gunicorn (8000)
- WebSocket istekleri: `yatta.com.tr/ws/` → Daphne ASGI (8001)

---

## 1. ASGI Server (Daphne)

### 1.1 Dependency Kontrolü

✅ **Daphne zaten kurulu** (`requirements.txt` içinde `daphne==4.1.0`)

### 1.2 Systemd Servis Dosyası

**Dosya:** `/etc/systemd/system/yatta-backend-asgi.service`

**Kaynak:** `backend/yatta-backend-asgi.service` (bu dosya)

**Kurulum Komutları:**
```bash
# Servis dosyasını kopyala
sudo cp /home/yatta/apps/backend/yatta-backend-asgi.service /etc/systemd/system/

# Systemd'yi yeniden yükle
sudo systemctl daemon-reload

# Servisi etkinleştir ve başlat
sudo systemctl enable --now yatta-backend-asgi

# Durum kontrolü
sudo systemctl status yatta-backend-asgi

# Log kontrolü
journalctl -u yatta-backend-asgi -n 50 --no-pager
```

**Beklenen Çıktı:**
- Servis `active (running)` durumunda olmalı
- Port 8001'de dinleme yapıyor olmalı: `sudo netstat -tlnp | grep 8001` veya `sudo ss -tlnp | grep 8001`

---

## 2. Redis Server (Ubuntu 24.04)

### 2.1 Kurulum

```bash
# Paket listesini güncelle
sudo apt update

# Redis'i kur
sudo apt install -y redis-server

# Redis'i etkinleştir ve başlat
sudo systemctl enable --now redis-server

# Durum kontrolü
sudo systemctl status redis-server
```

### 2.2 Test

```bash
# Redis CLI ile ping testi
redis-cli ping
# Beklenen çıktı: PONG

# Redis'in dinlediği portu kontrol et
sudo netstat -tlnp | grep 6379
# veya
sudo ss -tlnp | grep 6379
```

### 2.3 Redis Konfigürasyonu (Opsiyonel)

Redis varsayılan olarak `127.0.0.1:6379` üzerinde dinler. Bu CHECKPOINT-3 için yeterlidir.

Eğer production'da farklı bir konfigürasyon gerekiyorsa:
- Dosya: `/etc/redis/redis.conf`
- `bind 127.0.0.1` (güvenlik için sadece localhost)
- `port 6379` (varsayılan)

---

## 3. Nginx: WebSocket Proxy (/ws/)

### 3.1 Nginx Konfigürasyon Dosyasını Bul

```bash
# yatta.com.tr server block dosyasını bul
sudo nginx -T | grep -A 5 "server_name yatta.com.tr"

# Dosya yolu genellikle şu olur:
# /etc/nginx/sites-enabled/yatta.com.tr
# veya
# /etc/nginx/sites-available/yatta.com.tr
```

### 3.2 WebSocket Location Ekle

**ÖNEMLİ:** `/ws/` location'ı **diğer location'lardan ÖNCE** eklenmeli (Nginx location önceliği).

**Eklenecek Konfigürasyon:**
```nginx
# WebSocket proxy (yatta.com.tr server block içine)
location /ws/ {
    proxy_pass http://127.0.0.1:8001;
    proxy_http_version 1.1;
    
    # WebSocket upgrade headers
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    
    # Standard proxy headers
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    
    # WebSocket timeout (24 saat)
    proxy_read_timeout 86400;
    proxy_send_timeout 86400;
}
```

**Örnek Server Block Yapısı:**
```nginx
server {
    server_name yatta.com.tr;
    listen 80;
    listen 443 ssl http2;
    
    # SSL direktifleri (certbot tarafından yönetilir)
    
    # WebSocket proxy (ÖNCE eklenmeli)
    location /ws/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 86400;
        proxy_send_timeout 86400;
    }
    
    # Diğer location'lar (Next.js proxy, static files, vb.)
    location / {
        proxy_pass http://127.0.0.1:3000;
        # ... diğer proxy ayarları
    }
}
```

### 3.3 Nginx Test ve Reload

```bash
# Nginx konfigürasyonunu test et
sudo nginx -t

# Hata yoksa reload et
sudo systemctl reload nginx

# Nginx durumunu kontrol et
sudo systemctl status nginx
```

---

## 4. Doğrulama ve Test

### 4.1 Servis Durumları

```bash
# ASGI servis
sudo systemctl status yatta-backend-asgi

# Redis servis
sudo systemctl status redis-server

# Nginx servis
sudo systemctl status nginx
```

### 4.2 Port Kontrolleri

```bash
# ASGI (8001) dinliyor mu?
sudo ss -tlnp | grep 8001
# Beklenen: LISTEN 127.0.0.1:8001

# Redis (6379) dinliyor mu?
sudo ss -tlnp | grep 6379
# Beklenen: LISTEN 127.0.0.1:6379
```

### 4.3 WebSocket Handshake Testi

```bash
# Nginx access log'u izle
sudo tail -f /var/log/nginx/access.log

# ASGI servis log'unu izle
journalctl -u yatta-backend-asgi -f

# Browser'da test:
# 1. https://yatta.com.tr/profil/mesajlar sayfasına git
# 2. WebSocket bağlantısı açılmalı
# 3. Log'larda WS handshake görünmeli
```

### 4.4 Hızlı WebSocket Testi (curl)

```bash
# WebSocket upgrade isteği (HTTP 101 beklenir)
curl -i -N \
  -H "Connection: Upgrade" \
  -H "Upgrade: websocket" \
  -H "Sec-WebSocket-Version: 13" \
  -H "Sec-WebSocket-Key: test" \
  https://yatta.com.tr/ws/chat/inbox/

# Beklenen: HTTP/1.1 101 Switching Protocols
```

---

## 5. Hata Ayıklama

### 5.1 WebSocket 404 Hatası

**Neden:**
- Nginx `/ws/` location yanlış dosyada veya yanlış server_name bloğunda
- ASGI servis down (8001 dinlemiyor)

**Çözüm:**
```bash
# Nginx konfigürasyonunu kontrol et
sudo nginx -T | grep -A 10 "location /ws/"

# ASGI servis durumunu kontrol et
sudo systemctl status yatta-backend-asgi

# Port 8001'i kontrol et
sudo ss -tlnp | grep 8001
```

### 5.2 WebSocket 1006 (Connection Closed) Hatası

**Neden:**
- Upgrade header'ları eksik
- Auth middleware scope user None (JWT token geçersiz)

**Çözüm:**
- Nginx konfigürasyonunda `Upgrade` ve `Connection` header'larını kontrol et
- Frontend'de JWT token'ın doğru gönderildiğini kontrol et

### 5.3 "ImproperlyConfigured: settings are not configured" Hatası

**Neden:**
- `asgi.py` import sırası hatalı (Django settings yüklenmeden önce Channels import edilmiş)

**Çözüm:**
- `core/asgi.py` dosyasını kontrol et
- Django settings'in önce yüklendiğinden emin ol

### 5.4 Redis Connection Error

**Neden:**
- Redis servis çalışmıyor
- Redis host/port yanlış yapılandırılmış

**Çözüm:**
```bash
# Redis servis durumu
sudo systemctl status redis-server

# Redis test
redis-cli ping

# Backend .env dosyasında REDIS_HOST ve REDIS_PORT kontrol et
grep REDIS /home/yatta/apps/backend/.env
```

---

## 6. Rollback Planı

Eğer bir sorun çıkarsa geri dönüş için:

```bash
# 1. ASGI servisi durdur
sudo systemctl stop yatta-backend-asgi
sudo systemctl disable yatta-backend-asgi

# 2. Nginx'ten /ws/ location'ını kaldır
sudo nano /etc/nginx/sites-enabled/yatta.com.tr
# /ws/ location bloğunu sil

# 3. Nginx'i reload et
sudo nginx -t && sudo systemctl reload nginx

# 4. (Opsiyonel) CHANNEL_LAYERS'i InMemory'ye geri döndür
# backend/core/settings.py içinde:
# CHANNEL_LAYERS = {
#     "default": {
#         "BACKEND": "channels.layers.InMemoryChannelLayer"
#     }
# }
```

---

## 7. Sonraki Adımlar

**CHECKPOINT-3 tamamlandıktan sonra:**
- ✅ ASGI servis çalışıyor (8001)
- ✅ Redis çalışıyor (6379)
- ✅ Nginx WebSocket proxy aktif (/ws/)
- ➡️ **CHECKPOINT-4:** End-to-End Test

---

**Not:** Bu adımlar production sunucuda (`185.247.118.58`) uygulanmalıdır.
