"""
Custom Permissions for LuizStores.

Authorization: "What are you allowed to do?"
- Buyer → view products, place orders
- Seller → create/update own products
- Admin → everything

Usage:
    from accounts.permissions import IsSeller, IsAdmin
    
    class ProductCreateView(APIView):
        permission_classes = [IsAuthenticated, IsSeller]
"""

from rest_framework import permissions


class IsBuyer(permissions.BasePermission):
    """
    Permission check for Buyer role.
    """
    message = 'You must be a buyer to perform this action.'
    
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role == 'buyer'
        )


class IsSeller(permissions.BasePermission):
    """
    Permission check for Seller role.
    Only approved sellers can perform seller actions.
    """
    message = 'You must be an approved seller to perform this action.'
    
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role == 'seller' and
            request.user.is_seller_approved
        )


class IsSellerOrAdmin(permissions.BasePermission):
    """
    Permission check for Seller or Admin role.
    """
    message = 'You must be a seller or admin to perform this action.'
    
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        if request.user.role == 'admin':
            return True
        
        return (
            request.user.role == 'seller' and
            request.user.is_seller_approved
        )


class IsAdmin(permissions.BasePermission):
    """
    Permission check for Admin role.
    """
    message = 'You must be an admin to perform this action.'
    
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role == 'admin'
        )


class IsEmailVerified(permissions.BasePermission):
    """
    Permission check for email verification.
    Some actions require verified email.
    """
    message = 'You must verify your email to perform this action.'
    
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.is_email_verified
        )


class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Object-level permission to check if user is the owner or admin.
    Assumes the model has an 'owner' or 'user' attribute.
    """
    message = 'You do not have permission to modify this resource.'
    
    def has_object_permission(self, request, view, obj):
        if request.user.role == 'admin':
            return True
        
        # Check for owner attribute (for products, orders, etc.)
        if hasattr(obj, 'owner'):
            return obj.owner == request.user
        elif hasattr(obj, 'user'):
            return obj.user == request.user
        elif hasattr(obj, 'seller'):
            return obj.seller == request.user
        
        return False
