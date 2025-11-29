"""
Test kullanıcıları ve roller oluşturma scripti
Kullanım: python manage.py shell < create_test_users.py
veya: python manage.py shell -c "$(cat create_test_users.py)"
"""

from django.contrib.auth import get_user_model
from accounts.models import Role, UserRole

User = get_user_model()


def ensure_user(u, p):
    obj, _ = User.objects.get_or_create(
        username=u,
        defaults={"email": f"{u}@example.com", "is_active": True}
    )
    obj.set_password(p)
    obj.save()
    return obj


def set_role(u, slug):
    r = Role.objects.get(slug=slug)
    link, _ = UserRole.objects.get_or_create(user=u)
    link.role = r
    link.save()


u1 = ensure_user("seller_list_1", "Passw0rd!")
u2 = ensure_user("seller_book_1", "Passw0rd!")
u3 = ensure_user("buyer_1", "Passw0rd!")

set_role(u1, "seller_listing")
set_role(u2, "seller_booking")
set_role(u3, "buyer")

print("OK:", u1.username, u1.role_link.role.slug, "|", u2.username, u2.role_link.role.slug, "|", u3.username, u3.role_link.role.slug)

