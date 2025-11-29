# Backend E-posta Kurulumu ve Testi

## 1) Ortam değişkenlerini kontrol et

```bash
cd /home/yatta/apps/backend
source .venv/bin/activate

# Django check
python manage.py check
```

## 2) Test e-postası gönder (Django shell ile)

```bash
cd /home/yatta/apps/backend
source .venv/bin/activate

python manage.py shell << 'PYTHON'
from django.core.mail import send_mail
from django.conf import settings

print("EMAIL_HOST =", settings.EMAIL_HOST)
print("EMAIL_PORT =", settings.EMAIL_PORT)
print("EMAIL_USE_TLS =", settings.EMAIL_USE_TLS)
print("DEFAULT_FROM_EMAIL =", settings.DEFAULT_FROM_EMAIL)

send_mail(
    subject="Yatta e-posta test",
    message="Bu, Yatta Django backend üzerinden gönderilen test e-postasıdır.",
    from_email=None,  # None ise DEFAULT_FROM_EMAIL kullanılır
    recipient_list=["destek@yatta.com.tr"],  # Gerekirse değiştir
    fail_silently=False,
)
PYTHON
```

## 3) Hata durumunda kontrol edilecekler

* `.env` içinde:
  * EMAIL_HOST, EMAIL_PORT, EMAIL_USE_TLS
  * EMAIL_HOST_USER, EMAIL_HOST_PASSWORD

* Sunucu firewall / hosting panelinde:
  * 587 portu açık mı?

* Loglar:
  * `journalctl -u yatta-backend -n 100 --no-pager`

