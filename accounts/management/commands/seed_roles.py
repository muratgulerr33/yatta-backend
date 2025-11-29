from django.core.management.base import BaseCommand
from accounts.models import Role
from django.contrib.auth.models import Group

# RBAC V2 rolleri
ROLES = [
    {"slug": "admin",       "name": "Yönetici"},
    {"slug": "integration", "name": "Servis Hesabı (Entegrasyon)"},
    {"slug": "member",      "name": "Üye (Müşteri)"},
    {"slug": "partner",     "name": "Partner (Satıcı)"},
]

# RBAC V2 grupları
GROUPS = [
    {"name": "seller", "description": "Satıcı grubu (eski seller_listing kullanıcıları)"},
]


class Command(BaseCommand):
    help = "Seed RBAC V2 roles and groups (idempotent)"

    def handle(self, *args, **kwargs):
        # V2 rolleri oluştur/güncelle
        roles_created, roles_updated = 0, 0
        v2_slugs = [r["slug"] for r in ROLES]
        for data in ROLES:
            obj, is_created = Role.objects.update_or_create(
                slug=data["slug"],
                defaults={"name": data["name"], "is_active": True}
            )
            roles_created += int(is_created)
            roles_updated += int(not is_created)
        
        # Eski V1 rolleri pasif hale getir (seller_booking, seller_listing, buyer)
        old_roles = ["seller_booking", "seller_listing", "buyer"]
        deactivated = 0
        for old_slug in old_roles:
            updated = Role.objects.filter(slug=old_slug, is_active=True).update(is_active=False)
            deactivated += updated
        
        # Grupları oluştur/güncelle
        groups_created, groups_updated = 0, 0
        for data in GROUPS:
            obj, is_created = Group.objects.get_or_create(name=data["name"])
            groups_created += int(is_created)
            groups_updated += int(not is_created)
        
        self.stdout.write(self.style.SUCCESS(
            f"RBAC V2 seeded successfully:\n"
            f"  Roles: created={roles_created}, updated={roles_updated}, deactivated={deactivated}\n"
            f"  Groups: created={groups_created}, updated={groups_updated}"
        ))

