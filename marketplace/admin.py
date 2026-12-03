from django.contrib import admin
from .models import *
@admin.register(SellerInvite)
class InviteAdmin(admin.ModelAdmin):list_display=("token","email","is_active","expires_at","used_by");readonly_fields=("token","used_at","used_by")
@admin.register(SellerProfile)
class SellerAdmin(admin.ModelAdmin):list_display=("store_name","user","status","commission_percent");list_filter=("status",);search_fields=("store_name","user__email")
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):list_display=("name","seller","price","stock","is_approved","is_active");list_filter=("is_approved","is_active")
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):list_display=("id","customer_name","total","status","created_at");list_filter=("status",)
@admin.register(SellerPayout)
class PayoutAdmin(admin.ModelAdmin):list_display=("seller","order","amount","status","transfer_id");list_filter=("status",)
admin.site.register([Category,Address,CartItem,OrderItem,PaymentEvent,Shipment,ReturnRequest,Refund,Invoice,Notification,AuditLog])
