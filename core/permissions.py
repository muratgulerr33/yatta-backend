# core/permissions.py

# RBAC V2: partner/member rolleri ve 'seller' grubu kontrolü

from rest_framework.permissions import IsAuthenticated

def _user_role_slug(user):
    """Kullanıcının Role slug'ını güvenli şekilde döndür (None olabilir)."""
    try:
        return getattr(getattr(user, 'role_link', None), 'role', None) and user.role_link.role.slug
    except Exception:
        return None

class IsPartner(IsAuthenticated):
    # Amaç: Sadece partner (eski seller_booking) rolüne izin ver
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return _user_role_slug(request.user) == 'partner'

class IsMember(IsAuthenticated):
    # Amaç: Sadece member (eski buyer) rolüne izin ver
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return _user_role_slug(request.user) == 'member'

class InSellerGroup(IsAuthenticated):
    # Amaç: 'seller' grubunda olan kullanıcıları doğrula (eski seller_listing kullanıcıları buraya taşınır)
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.user.groups.filter(name='seller').exists()

# --- RBAC V2 geriye dönük uyumluluk (alias) ---

class IsAdmin(IsAuthenticated):
    # is_superuser veya is_staff ise izin ver
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return bool(getattr(request.user, "is_superuser", False) or getattr(request.user, "is_staff", False))

# V1 -> V2 eşleştirmeleri
class IsSellerBooking(IsPartner):    # eski ad → yeni rol
    pass

class IsSellerListing(InSellerGroup):  # eski ad → seller grubu kontrolü
    pass

class IsBuyer(IsMember):             # eski ad → yeni rol
    pass

def _role_slug(user):                # eski yardımcı fonksiyon adı
    return _user_role_slug(user)
