from rest_framework.permissions import SAFE_METHODS, BasePermission

from accounts.roles import Role


class RoleAccessPermission(BasePermission):
    """Backend role check. Views declare read_roles / write_roles / delete_roles."""

    message = "Your role is not permitted to perform this action."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.role == Role.SUPER_ADMIN or user.is_superuser:
            return True
        if request.method in SAFE_METHODS:
            roles = getattr(view, "read_roles", ())
        elif request.method == "DELETE":
            roles = getattr(view, "delete_roles", Role.ADMINS)
        else:
            roles = getattr(view, "write_roles", ())
        return user.role in roles


class RolePermissionFactory:
    """Builds permission classes for plain APIViews: RolePermissionFactory.allow(Role.DOCTOR, ...)."""

    @staticmethod
    def allow(*roles):
        class _Allowed(BasePermission):
            message = "Your role is not permitted to perform this action."

            def has_permission(self, request, view):
                u = request.user
                return bool(
                    u and u.is_authenticated and u.is_active
                    and (u.role in roles or u.role == Role.SUPER_ADMIN or u.is_superuser)
                )

        return _Allowed
