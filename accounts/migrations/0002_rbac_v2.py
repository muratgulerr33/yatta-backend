# Generated manually for RBAC V2 migration

from django.db import migrations
from django.contrib.auth.models import Group


def migrate_to_rbac_v2(apps, schema_editor):
    """RBAC V2: Rolleri güncelle ve seller grubunu oluştur"""
    Role = apps.get_model('accounts', 'Role')
    
    # V2 rolleri oluştur/güncelle
    v2_roles = [
        {"slug": "admin", "name": "Yönetici"},
        {"slug": "integration", "name": "Servis Hesabı (Entegrasyon)"},
        {"slug": "member", "name": "Üye (Müşteri)"},
        {"slug": "partner", "name": "Partner (Satıcı)"},
    ]
    
    for role_data in v2_roles:
        Role.objects.update_or_create(
            slug=role_data["slug"],
            defaults={"name": role_data["name"], "is_active": True}
        )
    
    # Eski V1 rolleri pasif hale getir
    old_slugs = ["seller_booking", "seller_listing", "buyer"]
    Role.objects.filter(slug__in=old_slugs).update(is_active=False)
    
    # Seller grubunu oluştur
    Group.objects.get_or_create(name="seller")


def reverse_rbac_v2(apps, schema_editor):
    """Geri alma: Eski rolleri aktif hale getir"""
    Role = apps.get_model('accounts', 'Role')
    old_slugs = ["seller_booking", "seller_listing", "buyer"]
    Role.objects.filter(slug__in=old_slugs).update(is_active=True)
    
    # Seller grubunu sil (opsiyonel)
    Group.objects.filter(name="seller").delete()


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
        ('auth', '0012_alter_user_first_name_max_length'),  # Group modeli için
    ]

    operations = [
        migrations.RunPython(migrate_to_rbac_v2, reverse_rbac_v2),
    ]

