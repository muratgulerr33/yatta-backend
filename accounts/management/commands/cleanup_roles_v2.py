# accounts/management/commands/cleanup_roles_v2.py

from django.core.management.base import BaseCommand

from django.contrib.auth.models import Group

from django.db import transaction


class Command(BaseCommand):

    help = "RBAC V2 temizlik: eski rolleri taşı ve sil (idempotent)."



    @transaction.atomic

    def handle(self, *args, **opts):

        from accounts.models import Role, UserRole



        # Hedef roller/grup

        member = Role.objects.filter(slug="member").first()

        partner = Role.objects.filter(slug="partner").first()

        seller_group, _ = Group.objects.get_or_create(name="seller")



        # Kaynak (eski) roller

        r_buyer          = Role.objects.filter(slug="buyer").first()

        r_seller_book    = Role.objects.filter(slug="seller_booking").first()

        r_seller_list    = Role.objects.filter(slug="seller_listing").first()



        moved = {"buyer": 0, "seller_booking": 0, "seller_listing": 0}



        # buyer -> member

        if r_buyer and member:

            qs = UserRole.objects.select_related("user").filter(role=r_buyer)

            for ur in qs:

                ur.role = member

                ur.save(update_fields=["role"])

                moved["buyer"] += 1



        # seller_booking -> partner

        if r_seller_book and partner:

            qs = UserRole.objects.select_related("user").filter(role=r_seller_book)

            for ur in qs:

                ur.role = partner

                ur.save(update_fields=["role"])

                moved["seller_booking"] += 1



        # seller_listing -> member + seller(grup)

        if r_seller_list and member:

            qs = UserRole.objects.select_related("user").filter(role=r_seller_list)

            for ur in qs:

                ur.role = member

                ur.save(update_fields=["role"])

                if ur.user_id:

                    ur.user.groups.add(seller_group)

                moved["seller_listing"] += 1



        # Eski rolleri güvenle sil (FK kalmadı)

        deleted = []

        for r in (r_seller_list, r_seller_book, r_buyer):

            if r:

                r.delete()

                deleted.append(r.slug)



        self.stdout.write(self.style.SUCCESS(

            f"Taşındı: {moved} | Silinen roller: {deleted}"

        ))

