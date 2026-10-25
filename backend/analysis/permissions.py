from rest_framework.exceptions import NotAuthenticated, PermissionDenied
from rest_framework.permissions import BasePermission


class IsSupabaseAuthenticated(BasePermission):
    """True when SupabaseJWTAuthentication attached a user to the request."""

    def has_permission(self, request, view):
        user = getattr(request, 'user', None)
        if not user or not getattr(user, 'is_authenticated', False):
            raise NotAuthenticated('Sign in to access analysis history.')
        return True


class IsAdmin(BasePermission):
    """Requires a signed-in Supabase user flagged as admin."""

    def has_permission(self, request, view):
        user = getattr(request, 'user', None)
        if not user or not getattr(user, 'is_authenticated', False):
            raise NotAuthenticated('Sign in required.')
        if not getattr(user, 'is_admin', False):
            raise PermissionDenied('Admin only.')
        return True
