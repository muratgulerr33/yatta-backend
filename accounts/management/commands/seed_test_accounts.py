from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from accounts.models import Role, UserRole
from main_app.models import PartnerProfile
from core.utils.slug import unique_slugify


class Command(BaseCommand):
    help = "Test partner ve member hesaplarını oluşturur."

    def handle(self, *args, **options):
        User = get_user_model()

        # Rolleri al
        partner_role = Role.objects.get(slug="partner")
        member_role = Role.objects.get(slug="member")

        # Seller grubu (şimdilik opsiyonel, sadece hazır olsun)
        seller_group = Group.objects.filter(name="seller").first()

        created_or_updated = []

        # Helper: user + role oluştur
        def create_user_with_role(username, email, password, full_name, role):
            first_name = full_name.split(" ")[0]
            last_name = " ".join(full_name.split(" ")[1:]) if len(full_name.split(" ")) > 1 else ""

            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": email,
                    "first_name": first_name,
                    "last_name": last_name,
                    "is_active": True,
                },
            )

            if not created:
                # Var olan kullanıcının temel bilgilerini güncelle
                user.email = email
                user.first_name = first_name
                user.last_name = last_name

            user.set_password(password)
            user.save()

            # Role link (accounts.UserRole) güncelle
            user_role, _ = UserRole.objects.get_or_create(user=user, defaults={"role": role})
            if user_role.role != role:
                user_role.role = role
                user_role.save()

            return user, created

        # 1) Test Partner 1 — Korhan Yatçılık Test
        p1_user, p1_created = create_user_with_role(
            username="test_partner_1",
            email="canankorhan@gmail.com",
            password="testkorhan1234",
            full_name="Canan Korhan",
            role=partner_role,
        )

        p1_profile, _ = PartnerProfile.objects.get_or_create(
            user=p1_user,
            defaults={
                "business_name": "korhan yatçılık test",
                "city": "Mersin",
                "district": "Yenişehir",
                "address": "eğriçam mahallesi adnan menderes bulvarı no33 mersin marina",
                "sector": "yatçılık, organizasyon",
                "phone": "05443559554",
                "email": "canankorhan@gmail.com",
                "description": "Mersin marinada eşsiz organizasyon ve yat turlarının vazgeçilmez adresi Korhan Yatçılık",
                "profile_image": "",
            },
        )

        # Slug'ı her zaman doğru şekilde üret
        p1_profile.business_name = "korhan yatçılık test"
        p1_profile.slug = ""  # Slug'ı temizle ki yeniden üretilsin
        p1_profile.save()  # save() metodu otomatik slug üretecek
        p1_profile.refresh_from_db()  # Veritabanından güncel slug'ı al

        created_or_updated.append(("test_partner_1", "partner", p1_profile.slug))

        # 2) Test Partner 2 — Natali Yatçılık
        p2_user, p2_created = create_user_with_role(
            username="test_partner_2",
            email="bulentkocak@gmail.com",
            password="testnatali1234",
            full_name="Bülent Koçak",
            role=partner_role,
        )

        p2_profile, _ = PartnerProfile.objects.get_or_create(
            user=p2_user,
            defaults={
                "business_name": "Natali Yatçılık",
                "city": "Mersin",
                "district": "Yenişehir",
                "address": "eğriçam mahallesi adnan menderes bulvarı no33 mersin marina",
                "sector": "yatçılık, organizasyon",
                "phone": "05445435566",
                "email": "bulentkocak@gmail.com",
                "description": "Mersin marinada unutulmaz deneyimler için hemen iletişime geçin",
                "profile_image": "",
            },
        )

        # Slug'ı her zaman doğru şekilde üret
        p2_profile.business_name = "Natali Yatçılık"
        p2_profile.slug = ""  # Slug'ı temizle ki yeniden üretilsin
        p2_profile.save()  # save() metodu otomatik slug üretecek
        p2_profile.refresh_from_db()  # Veritabanından güncel slug'ı al

        created_or_updated.append(("test_partner_2", "partner", p2_profile.slug))

        # 3) Test Member 1 — Murat Güler
        m1_user, m1_created = create_user_with_role(
            username="test_member_1",
            email="live.smileorganizasyon@gmail.com",
            password="testmurat1234",
            full_name="Murat Güler",
            role=member_role,
        )

        created_or_updated.append(("test_member_1", "member", None))

        # Özet çıktıyı yazdır
        self.stdout.write(self.style.SUCCESS("Test hesapları oluşturma/güncelleme tamamlandı:"))
        for username, role_slug, slug in created_or_updated:
            if slug:
                self.stdout.write(f"- {username}: role={role_slug}, slug={slug}")
            else:
                self.stdout.write(f"- {username}: role={role_slug}")

