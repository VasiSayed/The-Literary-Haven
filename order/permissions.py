from rest_framework import permissions


class IsOrderOwnerOrAdmin(permissions.BasePermission):
    """
    Custom permission to only allow owners of an order to view it
    or admins to view any order.
    """
    
    def has_object_permission(self, request, view, obj):
        # Admin users can access any order
        if request.user and request.user.is_staff:
            return True
        
        # Regular users can only access their own orders
        return obj.user == request.user


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow admins to edit
    but allow anyone to view.
    """
    
    def has_permission(self, request, view):
        # Read permissions are allowed to any authenticated user
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        
        # Write permissions are only allowed to admin users
        return request.user and request.user.is_staff