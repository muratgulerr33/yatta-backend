# Chat Channels V1 - Local Development

## Genel Bakış

Bu dokümantasyon, YATTA projesine Django Channels kullanarak eklenen 1-1 text chat özelliğinin local geliştirme ortamı için teknik detaylarını içerir.

**Versiyon:** V1  
**Ortam:** Local Development Only  
**Tarih:** 2025-12-07

---

## Modeller

### Conversation
İki kullanıcı arasındaki sohbet konuşmasını temsil eder.

**Alanlar:**
- `id`: Primary key
- `participants`: ManyToManyField - Sohbete katılan kullanıcılar
- `created_at`: DateTimeField - Oluşturulma tarihi
- `updated_at`: DateTimeField - Son güncelleme tarihi (son mesaj zamanı)

**Meta:**
- Sıralama: `-updated_at` (en yeni mesaj alan conversation'lar üstte)

### Message
Sohbet içindeki tek bir mesajı temsil eder.

**Alanlar:**
- `id`: Primary key
- `conversation`: ForeignKey - Hangi conversation'a ait
- `sender`: ForeignKey - Mesajı gönderen kullanıcı
- `text`: TextField - Mesaj içeriği
- `created_at`: DateTimeField - Gönderilme tarihi
- `read_at`: DateTimeField (nullable) - Okunma tarihi (V1'de kullanılmıyor)

**Meta:**
- Sıralama: `created_at` (kronolojik sıra)

---

## API Endpoints

### REST API

Tüm endpoint'ler `/api/v1/chat/` prefix'i ile başlar.

#### Conversation Endpoints

**GET `/api/v1/chat/conversations/`**
- Kullanıcının tüm conversation'larını listeler
- Sadece authenticated kullanıcılar erişebilir
- Response: `Conversation[]` (last_message ve last_message_at dahil)

**POST `/api/v1/chat/conversations/start_or_get/`**
- Yeni conversation başlatır veya mevcut olanı döndürür
- Body: `{ "target_user_id": number }`
- Response: `Conversation`

**GET `/api/v1/chat/conversations/{id}/`**
- Belirli bir conversation'ın detaylarını döndürür
- Sadece participant olan kullanıcılar erişebilir

#### Message Endpoints

**GET `/api/v1/chat/messages/?conversation={id}`**
- Belirli bir conversation'ın mesajlarını listeler
- Query parameter: `conversation` (conversation ID)
- Sadece participant olan kullanıcılar erişebilir
- Response: `Message[]`

**POST `/api/v1/chat/messages/`**
- Yeni mesaj oluşturur (REST API üzerinden)
- Body: `{ "conversation": number, "text": string }`
- Sender otomatik olarak current user olarak ayarlanır
- Response: `Message`

**Not:** V1'de mesaj gönderme öncelikle WebSocket üzerinden yapılır. REST API fallback olarak kullanılabilir.

---

## WebSocket

### Bağlantı

**URL Format:**
```
ws://localhost:8000/ws/chat/{conversation_id}/
```

**Örnek:**
```
ws://localhost:8000/ws/chat/1/
```

### Authentication

WebSocket bağlantısı için **Cookie JWT authentication** kullanılır. Tarayıcı otomatik olarak cookie'leri gönderir.

**Gereksinimler:**
1. Kullanıcı authenticated olmalı (`yatta_access` cookie mevcut)
2. Kullanıcı conversation'ın participant'ı olmalı

**Bağlantı Reddedilirse:**
- Auth yoksa: Bağlantı hemen kapatılır
- Participant değilse: Bağlantı hemen kapatılır

### Mesaj Formatı

#### Client → Server

```json
{
  "type": "message",
  "text": "Mesaj içeriği"
}
```

#### Server → Client

```json
{
  "id": 123,
  "sender": {
    "id": 1,
    "username": "kullanici_adi"
  },
  "text": "Mesaj içeriği",
  "created_at": "2025-12-07T10:30:00.000Z"
}
```

### Mesaj Akışı

1. Client WebSocket üzerinden mesaj gönderir (`type: "message"`)
2. Server mesajı veritabanına kaydeder
3. Server aynı conversation'a bağlı tüm client'lara mesajı yayınlar (group_send)
4. Her client `chat_message` handler'ı ile mesajı alır

---

## Frontend Entegrasyonu

### API Helper Fonksiyonları

**Dosya:** `frontend/lib/api/chat.ts`

**Fonksiyonlar:**
- `getConversations()`: Conversation listesini çeker
- `getMessages(conversationId)`: Belirli conversation'ın mesajlarını çeker
- `startOrGetConversation(targetUserId)`: Yeni conversation başlatır
- `sendMessage(conversationId, text)`: REST API üzerinden mesaj gönderir (fallback)
- `getChatWsUrl(conversationId)`: WebSocket URL'ini oluşturur

### UI Sayfası

**Dosya:** `frontend/app/profil/mesajlar/page.tsx`

**Özellikler:**
- Conversation listesi (sol panel)
- Mesaj listesi (sağ panel)
- WebSocket bağlantısı (otomatik)
- Real-time mesaj gönderme/alma
- Optimistic UI (mesaj gönderilirken hemen gösterilir)

---

## Bilinen Kısıtlar ve Notlar

### V1 Kısıtları

1. **Sadece Local Ortam:**
   - `InMemoryChannelLayer` kullanılıyor
   - Production için Redis channel layer gerekli
   - Multi-server deployment desteklenmiyor

2. **Sadece Text Mesajlar:**
   - Dosya/resim gönderme yok
   - Emoji desteği var (text olarak)

3. **Okundu Bilgisi:**
   - `read_at` alanı mevcut ama kullanılmıyor
   - V2'de implement edilecek

4. **Sadece 1-1 Chat:**
   - Grup sohbeti yok
   - Her conversation en fazla 2 participant içerir (şimdilik)

5. **Auth:**
   - Sadece authenticated kullanıcılar chat yapabilir
   - Member rolü zorunlu değil (her authenticated user chat yapabilir)

### Production'a Geçiş İçin Gerekenler

1. **Redis Channel Layer:**
   ```python
   CHANNEL_LAYERS = {
       "default": {
           "BACKEND": "channels_redis.core.RedisChannelLayer",
           "CONFIG": {
               "hosts": [("127.0.0.1", 6379)],
           },
       }
   }
   ```

2. **ASGI Server:**
   - `daphne` veya `uvicorn` kullanılmalı
   - `runserver` production için uygun değil

3. **WebSocket Proxy:**
   - Nginx veya benzeri reverse proxy gerekli
   - WebSocket upgrade header'ları yönetilmeli

4. **Error Handling:**
   - WebSocket bağlantı hataları için retry mekanizması
   - Offline durum yönetimi

---

## Test Senaryoları

### Senaryo 1: Yeni Conversation Başlatma

1. User A, User B ile conversation başlatır
2. `POST /api/v1/chat/conversations/start_or_get/` endpoint'ini çağırır
3. Yeni conversation oluşturulur veya mevcut olan döndürülür

### Senaryo 2: Real-time Mesajlaşma

1. User A ve User B aynı conversation'ı açık tutar (farklı browser/sekme)
2. User A mesaj gönderir
3. User B anında mesajı görür (sayfa refresh olmadan)
4. Mesaj veritabanına kaydedilir

### Senaryo 3: Sayfa Refresh

1. User conversation'ı açık tutar
2. Sayfayı refresh eder
3. Eski mesajlar REST API'den yüklenir
4. Yeni mesajlar WebSocket üzerinden akmaya devam eder

### Senaryo 4: Auth Kontrolü

1. Unauthenticated user WebSocket'e bağlanmaya çalışır
2. Bağlantı reddedilir
3. REST API endpoint'leri 401 döner

---

## Migration Komutları

Chat app'i için migration'ları çalıştırmak için:

```bash
cd /Users/apple/Desktop/apps/backend
source .venv/bin/activate
python manage.py makemigrations chat
python manage.py migrate
```

---

## Sorun Giderme

### WebSocket Bağlantı Hatası

**Sorun:** WebSocket bağlantısı kurulamıyor

**Çözüm:**
1. Backend'in ASGI modunda çalıştığından emin olun
2. `ASGI_APPLICATION` ayarının doğru olduğunu kontrol edin
3. Cookie'lerin gönderildiğinden emin olun (browser DevTools → Network → WS)

### Mesajlar Görünmüyor

**Sorun:** Mesajlar gönderiliyor ama görünmüyor

**Çözüm:**
1. Conversation participant kontrolü yapın
2. WebSocket bağlantısının açık olduğunu kontrol edin
3. Browser console'da hata mesajlarını kontrol edin

### Migration Hataları

**Sorun:** Migration çalışmıyor

**Çözüm:**
1. `chat` app'inin `INSTALLED_APPS` içinde olduğundan emin olun
2. Veritabanı bağlantısını kontrol edin
3. Önceki migration'ların uygulandığından emin olun

---

## İletişim ve Destek

Bu dokümantasyon V1 için geçerlidir. V2 güncellemeleri için proje dokümantasyonuna bakın.

**Son Güncelleme:** 2025-12-07
