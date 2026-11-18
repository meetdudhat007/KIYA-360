"""Shared API building blocks: role-gated permissions and a viewset that
records who made and changed each record."""

from rest_framework import permissions, viewsets

from accounts.models import SYSTEM_MANAGER


class RolePermission(permissions.BasePermission):
    """Anyone signed in may read; only the view's write_roles may change.

    A view lists the roles allowed to write as `write_roles`. A superuser may
    always write.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.has_role(*getattr(view, "write_roles", (SYSTEM_MANAGER,)))


class RecordViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    write_roles = (SYSTEM_MANAGER,)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, updated_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)
