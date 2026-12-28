from rest_framework.permissions import BasePermission


class HasRole(BasePermission):
    """Allow a request when the user's role is listed for the current view action."""

    def has_permission(self, request, view):
        allowed = getattr(view, "role_permissions", {}).get(view.action, ())
        return bool(request.user and request.user.is_authenticated and request.user.role in allowed)
