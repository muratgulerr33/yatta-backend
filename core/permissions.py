# core/permissions.py

# RBAC V2: partner/member rolleri

from rest_framework.permissions import IsAuthenticated, BasePermission

def _user_role_slug(user):
    """Kullanıcının role slug'ını güvenli şekilde döndür."""
    try:
        role_link = getattr(user, "role_link", None)
        role = getattr(role_link, "role", None)
        return getattr(role, "slug", None)
    except Exception:
        return None


class IsPartner(IsAuthenticated):
    """Partner rolü kontrolü"""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return _user_role_slug(request.user) == "partner"


class IsMember(IsAuthenticated):
    """Member rolü kontrolü"""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return _user_role_slug(request.user) == "member"


class IsAdmin(IsAuthenticated):
    """Admin kontrolü (superuser veya staff)"""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return bool(
            getattr(request.user, "is_superuser", False)
            or getattr(request.user, "is_staff", False)
        )


class IsListingOwner(IsAuthenticated):
    """Sadece ilan sahibi işlem yapabilir (object-level permission)"""

    def has_permission(self, request, view):
        # Genel: sadece login kullanıcı
        return super().has_permission(request, view)

    def has_object_permission(self, request, view, obj):
        # İlan sahibi mi?
        return getattr(obj, "owner_id", None) == getattr(request.user, "id", None)
