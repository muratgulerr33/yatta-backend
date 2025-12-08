import logging
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)

ADMIN_EMAIL = getattr(settings, "ADMIN_EMAIL", settings.DEFAULT_FROM_EMAIL)


def _listing_recipients(listing):
    """İlan için e-posta alıcılarını döndür (kullanıcı + admin)"""
    user_email = getattr(getattr(listing, "owner", None), "email", None)
    admin_email = getattr(settings, "LISTING_NOTIFICATION_EMAIL", None) or getattr(settings, "DEFAULT_FROM_EMAIL", None)

    recipients = []
    if user_email:
        recipients.append(user_email)
    if admin_email and admin_email not in recipients:
        recipients.append(admin_email)
    return recipients


def send_listing_created_email(listing):
    """İlan oluşturulduğunda e-posta gönder"""
    recipients = _listing_recipients(listing)
    if not recipients:
        return
    subject = "[YATTA] Yeni ilanınız kaydedildi"
    message = (
        f"Merhaba,\n\n"
        f"'{listing.title}' başlıklı ilanınız incelenmek üzere kaydedildi.\n"
        f"Durum: {listing.get_status_display()}\n\n"
        "YATTA ekibi"
    )
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, recipients, fail_silently=True)


def send_listing_updated_email(listing):
    """İlan güncellendiğinde e-posta gönder"""
    recipients = _listing_recipients(listing)
    if not recipients:
        return
    subject = "[YATTA] İlanınız güncellendi"
    message = (
        f"Merhaba,\n\n"
        f"'{listing.title}' başlıklı ilanınız güncellendi.\n"
        f"Mevcut durum: {listing.get_status_display()}\n\n"
        "YATTA ekibi"
    )
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, recipients, fail_silently=True)


def send_listing_deleted_email(listing, title_snapshot=None):
    """İlan silindiğinde e-posta gönder"""
    recipients = _listing_recipients(listing)
    if not recipients:
        return
    title = title_snapshot or listing.title
    subject = "[YATTA] İlanınız silindi"
    message = (
        f"Merhaba,\n\n"
        f"'{title}' başlıklı ilanınız silindi.\n\n"
        "YATTA ekibi"
    )
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, recipients, fail_silently=True)


def _send_email(subject: str, template_name: str, context: dict, recipients: list[str]) -> None:
    """
    Ortak e-posta gönderim helper'ı.
    Plain text veya basit HTML template kullanır.
    """
    try:
        body = render_to_string(template_name, context)
        send_mail(
            subject=subject,
            message=body,
            from_email=None,  # None → DEFAULT_FROM_EMAIL
            recipient_list=recipients,
            fail_silently=True,  # Prod'da uygulama durmasın
        )
    except Exception:
        logger.exception("Email sending failed for %s", template_name)


def send_welcome_email(user):
    """Yeni üye hoş geldin maili"""
    if not user or not user.email:
        return
    context = {"user": user}
    _send_email(
        subject="[YATTA] Aramıza hoş geldiniz",
        template_name="emails/welcome.html",
        context=context,
        recipients=[user.email],
    )


def send_new_user_notification(user):
    """Admin'e yeni üye bildirimi"""
    if not user:
        return
    context = {"user": user}
    _send_email(
        subject="[YATTA] Yeni üye kaydı",
        template_name="emails/admin_new_user.html",
        context=context,
        recipients=[ADMIN_EMAIL],
    )


def send_listing_published_email(listing):
    """İlan yayına alındı bildirimi"""
    if not listing or not listing.owner or not listing.owner.email:
        return
    context = {"listing": listing, "user": listing.owner}
    _send_email(
        subject="[YATTA] İlanınız yayında",
        template_name="emails/listing_published.html",
        context=context,
        recipients=[listing.owner.email],
    )


def send_new_listing_notification(listing):
    """Admin'e yeni ilan bildirimi"""
    if not listing:
        return
    context = {"listing": listing, "user": listing.owner}
    _send_email(
        subject="[YATTA] Yeni ilan gönderildi",
        template_name="emails/admin_new_listing.html",
        context=context,
        recipients=[ADMIN_EMAIL],
    )

