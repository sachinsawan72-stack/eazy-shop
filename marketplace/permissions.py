from rest_framework.permissions import BasePermission
class ApprovedSeller(BasePermission):
    def has_permission(self,request,view):
        return bool(request.user and request.user.is_authenticated and hasattr(request.user,"seller_profile") and request.user.seller_profile.status=="approved")
