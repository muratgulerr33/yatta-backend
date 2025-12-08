from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver

from .models import Listing, ListingStatus
from .emails import (
    send_listing_created_email,
    send_listing_updated_email,
    send_listing_deleted_email,
    send_listing_published_email,
    send_new_listing_notification,
)


@receiver(pre_save, sender=Listing)
def listing_pre_save(sender, instance, **kwargs):
    """İlan kaydedilmeden önce önceki status'ü yakala"""
    if instance.pk:
        try:
            previous = Listing.objects.get(pk=instance.pk)
            instance._previous_status = previous.status
        except Listing.DoesNotExist:
            instance._previous_status = None
    else:
        instance._previous_status = None


@receiver(post_save, sender=Listing)
def listing_post_save(sender, instance, created, **kwargs):
    """İlan kaydedildiğinde veya güncellendiğinde e-posta gönder"""
    # Yeni kayıt
    if created:
        send_listing_created_email(instance)
        send_new_listing_notification(instance)
        return

    # Güncelleme
    send_listing_updated_email(instance)
    
    # Status değişimi kontrolü: DRAFT → PUBLISHED geçişi
    previous_status = getattr(instance, "_previous_status", None)
    current_status = instance.status
    
    if previous_status != ListingStatus.PUBLISHED and current_status == ListingStatus.PUBLISHED:
        send_listing_published_email(instance)


@receiver(post_delete, sender=Listing)
def listing_post_delete(sender, instance, **kwargs):
    """İlan silindiğinde e-posta gönder"""
    send_listing_deleted_email(instance, title_snapshot=getattr(instance, "title", None))

