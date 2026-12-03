from django.urls import path
from .views import *
urlpatterns=[
path("products/",PublicProducts.as_view()),path("auth/register/",Register.as_view()),path("auth/login/",Login.as_view()),path("auth/profile/",Profile.as_view()),path("auth/orders/",OrderList.as_view()),
path("admin/invites/",InviteCreate.as_view()),path("seller/apply/",SellerApply.as_view()),path("seller/dashboard/",SellerDashboard.as_view()),path("seller/products/",SellerProducts.as_view()),
path("addresses/",AddressAPI.as_view()),path("cart/",CartAPI.as_view()),path("checkout/",Checkout.as_view()),path("payments/verify/",PaymentVerify.as_view()),path("payments/webhook/",Webhook.as_view()),
path("orders/<int:pk>/status/",AdminOrderStatus.as_view()),path("orders/<int:pk>/shipment/",ShipmentAPI.as_view()),path("orders/<int:pk>/invoice/",InvoiceAPI.as_view()),
path("returns/",ReturnAPI.as_view()),path("admin/orders/<int:pk>/refund/",RefundAPI.as_view()),path("admin/reports/",AdminReport.as_view())]
