import uuid
from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class SellerInvite(models.Model):
    token=models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    email=models.EmailField(blank=True); is_active=models.BooleanField(default=True)
    expires_at=models.DateTimeField(); created_by=models.ForeignKey(User,null=True,blank=True,on_delete=models.SET_NULL,related_name="invites")
    used_by=models.ForeignKey(User,null=True,blank=True,on_delete=models.SET_NULL,related_name="used_invites")
    used_at=models.DateTimeField(null=True,blank=True)
    def valid_for(self,email):
        return self.is_active and not self.used_at and self.expires_at>timezone.now() and (not self.email or self.email.lower()==email.lower())

class SellerProfile(models.Model):
    STATUS=[("pending","Pending"),("approved","Approved"),("rejected","Rejected"),("suspended","Suspended")]
    user=models.OneToOneField(User,on_delete=models.CASCADE,related_name="seller_profile")
    store_name=models.CharField(max_length=160); phone=models.CharField(max_length=20); address=models.TextField()
    tax_id=models.CharField(max_length=30,blank=True); status=models.CharField(max_length=20,choices=STATUS,default="pending")
    commission_percent=models.DecimalField(max_digits=5,decimal_places=2,default=10)
    razorpay_account_id=models.CharField(max_length=100,blank=True); invite=models.ForeignKey(SellerInvite,null=True,blank=True,on_delete=models.SET_NULL)
    created_at=models.DateTimeField(auto_now_add=True)

class Category(models.Model):
    name=models.CharField(max_length=100,unique=True); slug=models.SlugField(unique=True)
    def __str__(self): return self.name

class Product(models.Model):
    seller=models.ForeignKey(SellerProfile,on_delete=models.PROTECT,related_name="products")
    category=models.ForeignKey(Category,null=True,blank=True,on_delete=models.SET_NULL)
    name=models.CharField(max_length=200); description=models.TextField(blank=True)
    price=models.DecimalField(max_digits=10,decimal_places=2); stock=models.PositiveIntegerField(default=0)
    image_url=models.URLField(blank=True); is_approved=models.BooleanField(default=False); is_active=models.BooleanField(default=True)
    created_at=models.DateTimeField(auto_now_add=True)

class Address(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE,related_name="addresses")
    label=models.CharField(max_length=40,default="Home"); full_name=models.CharField(max_length=150)
    phone=models.CharField(max_length=20); line1=models.CharField(max_length=250); line2=models.CharField(max_length=250,blank=True)
    city=models.CharField(max_length=100); state=models.CharField(max_length=100); pincode=models.CharField(max_length=10)
    is_default=models.BooleanField(default=False)

class CartItem(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE,related_name="cart_items")
    product=models.ForeignKey(Product,on_delete=models.CASCADE); quantity=models.PositiveIntegerField(default=1)
    class Meta: constraints=[models.UniqueConstraint(fields=["user","product"],name="unique_user_product_cart")]

class Order(models.Model):
    STATUS=[("awaiting_payment","Awaiting payment"),("paid","Paid"),("processing","Processing"),("shipped","Shipped"),("delivered","Delivered"),("cancelled","Cancelled"),("refund_pending","Refund pending"),("refunded","Refunded")]
    customer=models.ForeignKey(User,null=True,blank=True,on_delete=models.SET_NULL,related_name="orders")
    customer_name=models.CharField(max_length=150); email=models.EmailField(); phone=models.CharField(max_length=20); shipping_address=models.JSONField(default=dict)
    subtotal=models.DecimalField(max_digits=12,decimal_places=2,default=0); shipping_fee=models.DecimalField(max_digits=10,decimal_places=2,default=0)
    commission_total=models.DecimalField(max_digits=12,decimal_places=2,default=0); total=models.DecimalField(max_digits=12,decimal_places=2,default=0)
    status=models.CharField(max_length=30,choices=STATUS,default="awaiting_payment")
    razorpay_order_id=models.CharField(max_length=100,blank=True); razorpay_payment_id=models.CharField(max_length=100,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)

class OrderItem(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name="items")
    product=models.ForeignKey(Product,on_delete=models.PROTECT); seller=models.ForeignKey(SellerProfile,on_delete=models.PROTECT)
    product_name=models.CharField(max_length=200); unit_price=models.DecimalField(max_digits=10,decimal_places=2)
    quantity=models.PositiveIntegerField(); commission_amount=models.DecimalField(max_digits=12,decimal_places=2)
    seller_amount=models.DecimalField(max_digits=12,decimal_places=2)

class PaymentEvent(models.Model):
    event_id=models.CharField(max_length=150,unique=True); event_type=models.CharField(max_length=100); received_at=models.DateTimeField(auto_now_add=True)

class SellerPayout(models.Model):
    STATUS=[("pending","Pending"),("processing","Processing"),("paid","Paid"),("on_hold","On hold")]
    seller=models.ForeignKey(SellerProfile,on_delete=models.PROTECT,related_name="payouts")
    order=models.ForeignKey(Order,on_delete=models.PROTECT); amount=models.DecimalField(max_digits=12,decimal_places=2)
    status=models.CharField(max_length=20,choices=STATUS,default="pending"); transfer_id=models.CharField(max_length=120,blank=True)
    created_at=models.DateTimeField(auto_now_add=True); paid_at=models.DateTimeField(null=True,blank=True)
    class Meta: constraints=[models.UniqueConstraint(fields=["seller","order"],name="unique_seller_order_payout")]

class Shipment(models.Model):
    STATUS=[("pending","Pending"),("picked_up","Picked up"),("in_transit","In transit"),("out_for_delivery","Out for delivery"),("delivered","Delivered"),("exception","Exception")]
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name="shipments"); seller=models.ForeignKey(SellerProfile,on_delete=models.PROTECT)
    carrier=models.CharField(max_length=100,blank=True); tracking_number=models.CharField(max_length=120,blank=True)
    tracking_url=models.URLField(blank=True); status=models.CharField(max_length=30,choices=STATUS,default="pending")
    updated_at=models.DateTimeField(auto_now=True)

class ReturnRequest(models.Model):
    STATUS=[("requested","Requested"),("approved","Approved"),("rejected","Rejected"),("picked_up","Picked up"),("refunded","Refunded")]
    order_item=models.ForeignKey(OrderItem,on_delete=models.PROTECT); customer=models.ForeignKey(User,on_delete=models.PROTECT)
    reason=models.TextField(); status=models.CharField(max_length=20,choices=STATUS,default="requested")
    admin_note=models.TextField(blank=True); created_at=models.DateTimeField(auto_now_add=True)

class Refund(models.Model):
    order=models.ForeignKey(Order,on_delete=models.PROTECT,related_name="refunds")
    amount=models.DecimalField(max_digits=12,decimal_places=2); reason=models.TextField()
    gateway_refund_id=models.CharField(max_length=120,blank=True); status=models.CharField(max_length=30,default="requested")
    created_at=models.DateTimeField(auto_now_add=True)

class Invoice(models.Model):
    order=models.OneToOneField(Order,on_delete=models.PROTECT,related_name="invoice")
    invoice_number=models.CharField(max_length=50,unique=True); seller_gstin=models.CharField(max_length=20,blank=True)
    buyer_details=models.JSONField(default=dict); taxable_value=models.DecimalField(max_digits=12,decimal_places=2)
    tax_amount=models.DecimalField(max_digits=12,decimal_places=2,default=0); total=models.DecimalField(max_digits=12,decimal_places=2)
    created_at=models.DateTimeField(auto_now_add=True)

class Notification(models.Model):
    user=models.ForeignKey(User,null=True,blank=True,on_delete=models.CASCADE)
    email=models.EmailField(blank=True); phone=models.CharField(max_length=20,blank=True)
    channel=models.CharField(max_length=20,default="in_app"); subject=models.CharField(max_length=200); message=models.TextField()
    sent_at=models.DateTimeField(null=True,blank=True); created_at=models.DateTimeField(auto_now_add=True)

class AuditLog(models.Model):
    actor=models.ForeignKey(User,null=True,blank=True,on_delete=models.SET_NULL); action=models.CharField(max_length=120)
    object_type=models.CharField(max_length=100); object_id=models.CharField(max_length=100,blank=True)
    metadata=models.JSONField(default=dict); created_at=models.DateTimeField(auto_now_add=True)
