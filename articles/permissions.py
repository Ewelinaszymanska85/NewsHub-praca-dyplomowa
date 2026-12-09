from rest_framework import permissions


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Odczyt (GET, HEAD, OPTIONS) dla wszystkich,
    zapis (POST, PUT, PATCH, DELETE) tylko dla personelu (is_staff).
    """

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True

        return bool(request.user and request.user.is_staff)


class IsOwnerOrAdminOrReadOnly(permissions.BasePermission):
    """
    Odczyt dla wszystkich. Zmiana lub usunięcie obiektu tylko przez
    jego autora (submitted_by) albo przez personel (is_staff).

    Artykuły z RSS nie mają autora, więc może je zmieniać tylko personel.
    """

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        return bool(
            request.user.is_staff
            or obj.submitted_by_id == request.user.id
        )
