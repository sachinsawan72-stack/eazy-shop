import hmac,hashlib,json,uuid
from decimal import Decimal
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Sum
from django.http import HttpResponse
from django.utils import timezone
from django.core.mail import send_mail
from rest_framework import generics,permissions,status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import *
from .serializers import ProductSerializer,RegisterSerializer
from .permissions import ApprovedSeller

def notify(user,subject,message,email="",phone=""):
    n=Notification.objects.create(user=user,email=email or (user.email if user else ""),phone=phone,subject=subject,message=message)
    if n.email:
        try: send_mail(subject,message,settings.DEFAULT_FROM_EMAIL,[n.email],fail_silently=True); n.sent_at=timezone.now(); n.save(update_fields=["sent_at"])
        except Exception: pass
    return n

class PublicProducts(generics.ListAPIView):
    permission_classes=[permissions.AllowAny]; serializer_class=ProductSerializer
    def get_queryset(self):
        q=Product.objects.filter(is_active=True,is_approved=True,seller__status="approved").select_related("seller")
        term=self.request.query_params.get("q","")
        return q.filter(name__icontains=term) if term else q

class Register(APIView):
    permission_classes=[permissions.AllowAny]
    def post(self,r):
        s=RegisterSerializer(data=r.data); s.is_valid(raise_exception=True); d=s.validated_data
        u=User.objects.create_user(d["username"],d["email"],d["password"]); t=Token.objects.create(user=u)
        return Response({"token":t.key},status=201)
class Login(APIView):
    permission_classes=[permissions.AllowAny]
    def post(self,r):
        u=authenticate(username=r.data.get("username",""),password=r.data.get("password",""))
        if not u:return Response({"error":"Invalid login"},status=400)
        t,_=Token.objects.get_or_create(user=u);return Response({"token":t.key})
class Profile(APIView):
    def get(self,r):return Response({"username":r.user.username,"email":r.user.email,"name":r.user.get_full_name()})
class InviteCreate(APIView):
    permission_classes=[permissions.IsAdminUser]
    def post(self,r):
        email=r.data.get("email",""); days=min(max(int(r.data.get("expires_days",7)),1),30)
        i=SellerInvite.objects.create(email=email,expires_at=timezone.now()+timedelta(days=days),created_by=r.user)
        return Response({"invite_code":str(i.token),"expires_at":i.expires_at},status=201)
class SellerApply(APIView):
    permission_classes=[permissions.AllowAny]
    def post(self,r):
        try:
            i=SellerInvite.objects.get(token=r.data["invite_code"])
            email=r.data["email"]
            if not i.valid_for(email):return Response({"error":"Invalid/expired invite"},status=400)
            with transaction.atomic():
                i=SellerInvite.objects.select_for_update().get(pk=i.pk)
                if not i.valid_for(email):return Response({"error":"Invite already used"},status=400)
                if User.objects.filter(username=r.data["username"]).exists():return Response({"error":"Username exists"},status=400)
                u=User.objects.create_user(r.data["username"],email,r.data["password"])
                s=SellerProfile.objects.create(user=u,store_name=r.data["store_name"],phone=r.data["phone"],address=r.data["address"],invite=i)
                i.used_by=u;i.used_at=timezone.now();i.is_active=False;i.save()
            return Response({"seller_id":s.id,"status":s.status},status=201)
        except (KeyError,SellerInvite.DoesNotExist):return Response({"error":"Invalid invite or missing fields"},status=400)
class SellerDashboard(APIView):
    permission_classes=[ApprovedSeller]
    def get(self,r):
        s=r.user.seller_profile
        return Response({"store":s.store_name,"commission_percent":str(s.commission_percent),"products":s.products.count(),
          "orders":OrderItem.objects.filter(seller=s).count(),"pending_payout":str(s.payouts.filter(status="pending").aggregate(v=Sum("amount"))["v"] or 0)})
class SellerProducts(APIView):
    permission_classes=[ApprovedSeller]
    def get(self,r):return Response(ProductSerializer(r.user.seller_profile.products.all(),many=True).data)
    def post(self,r):
        d=r.data.copy();d["seller"]=r.user.seller_profile.id
        s=ProductSerializer(data=d);s.is_valid(raise_exception=True);p=s.save(seller=r.user.seller_profile,is_approved=False)
        return Response({"id":p.id,"message":"Submitted for admin approval"},status=201)
class AddressAPI(APIView):
    def get(self,r):return Response(list(Address.objects.filter(user=r.user).values()))
    def post(self,r):
        d=r.data.copy();d["user"]=r.user
        a=Address.objects.create(user=r.user,label=d.get("label","Home"),full_name=d["full_name"],phone=d["phone"],line1=d["line1"],line2=d.get("line2",""),city=d["city"],state=d["state"],pincode=d["pincode"],is_default=d.get("is_default",False))
        return Response({"id":a.id},status=201)
class CartAPI(APIView):
    def get(self,r):return Response([{"id":x.id,"product_id":x.product_id,"name":x.product.name,"price":str(x.product.price),"quantity":x.quantity} for x in CartItem.objects.filter(user=r.user).select_related("product")])
    def post(self,r):
        p=Product.objects.get(pk=r.data["product_id"],is_approved=True,is_active=True,seller__status="approved")
        q=int(r.data.get("quantity",1))
        if q<1 or q>p.stock:return Response({"error":"Invalid quantity"},status=400)
        item,_=CartItem.objects.get_or_create(user=r.user,product=p);item.quantity=q;item.save()
        return Response({"message":"Cart updated"})
    def delete(self,r):
        CartItem.objects.filter(user=r.user,product_id=r.data.get("product_id")).delete();return Response({"message":"Removed"})
class Checkout(APIView):
    def post(self,r):
        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:return Response({"error":"Configure Razorpay keys first"},status=503)
        rows=r.data.get("items",[])
        if not rows:return Response({"error":"Cart empty"},status=400)
        try:
            with transaction.atomic():
                order=Order.objects.create(customer=r.user if r.user.is_authenticated else None,customer_name=r.data["name"],email=r.data["email"],phone=r.data["phone"],shipping_address=r.data["address"])
                subtotal=Decimal("0"); fees=Decimal("0")
                for row in rows:
                    p=Product.objects.select_for_update().get(pk=row["product_id"],is_approved=True,is_active=True,seller__status="approved")
                    qty=int(row["quantity"])
                    if qty<1 or qty>p.stock:raise ValueError("Insufficient stock")
                    line=p.price*qty; fee=(line*p.seller.commission_percent/Decimal(100)).quantize(Decimal("0.01"))
                    OrderItem.objects.create(order=order,product=p,seller=p.seller,product_name=p.name,unit_price=p.price,quantity=qty,commission_amount=fee,seller_amount=line-fee)
                    subtotal+=line;fees+=fee
                order.subtotal=subtotal;order.commission_total=fees;order.total=subtotal;order.save()
            import razorpay
            client=razorpay.Client(auth=(settings.RAZORPAY_KEY_ID,settings.RAZORPAY_KEY_SECRET))
            rz=client.order.create({"amount":int(order.total*100),"currency":"INR","receipt":f"mse-{order.id}"})
            order.razorpay_order_id=rz["id"];order.save()
            return Response({"order_id":order.id,"razorpay_order_id":rz["id"],"amount":int(order.total*100),"key":settings.RAZORPAY_KEY_ID},status=201)
        except (KeyError,ValueError,Product.DoesNotExist) as e:return Response({"error":str(e)},status=400)
class PaymentVerify(APIView):
    permission_classes=[permissions.AllowAny]
    def post(self,r):
        try:
            o=Order.objects.get(pk=r.data["order_id"]);pid=r.data["razorpay_payment_id"];rid=r.data["razorpay_order_id"];sig=r.data["razorpay_signature"]
            msg=f"{rid}|{pid}".encode();expected=hmac.new(settings.RAZORPAY_KEY_SECRET.encode(),msg,hashlib.sha256).hexdigest()
            if rid!=o.razorpay_order_id or not hmac.compare_digest(expected,sig):return Response({"error":"Signature verification failed"},status=400)
            with transaction.atomic():
                o=Order.objects.select_for_update().get(pk=o.pk)
                if o.status!="paid":
                    o.status="paid";o.razorpay_payment_id=pid;o.save()
                    for sid in o.items.values_list("seller_id",flat=True).distinct():
                        items=o.items.filter(seller_id=sid);amount=sum((x.seller_amount for x in items),Decimal("0"))
                        SellerPayout.objects.get_or_create(seller_id=sid,order=o,defaults={"amount":amount})
                    notify(o.customer,"Order payment received",f"Your order #{o.id} payment was verified.",o.email,o.phone)
            return Response({"status":"paid","order_id":o.id})
        except (KeyError,Order.DoesNotExist):return Response({"error":"Order not found or incomplete"},status=400)
class OrderList(APIView):
    def get(self,r):
        return Response([{"id":o.id,"total":str(o.total),"status":o.status,"created":o.created_at,"items":[{"name":i.product_name,"qty":i.quantity} for i in o.items.all()]} for o in Order.objects.filter(customer=r.user).order_by("-id")])
class AdminOrderStatus(APIView):
    permission_classes=[permissions.IsAdminUser]
    def post(self,r,pk):
        o=Order.objects.get(pk=pk);new=r.data.get("status")
        allowed={"processing","shipped","delivered","cancelled","refund_pending","refunded"}
        if new not in allowed:return Response({"error":"Invalid status"},status=400)
        o.status=new;o.save();notify(o.customer,f"Order #{o.id} update",f"Order status: {new}",o.email,o.phone)
        return Response({"status":o.status})
class ShipmentAPI(APIView):
    def get(self,r,pk):
        o=Order.objects.get(pk=pk)
        if not r.user.is_staff and o.customer_id!=r.user.id:return Response(status=403)
        return Response(list(o.shipments.values("carrier","tracking_number","tracking_url","status","updated_at")))
    def post(self,r,pk):
        if not r.user.is_staff:return Response(status=403)
        o=Order.objects.get(pk=pk);s=Shipment.objects.create(order=o,seller_id=r.data["seller_id"],carrier=r.data.get("carrier",""),tracking_number=r.data.get("tracking_number",""),tracking_url=r.data.get("tracking_url",""),status=r.data.get("status","pending"))
        return Response({"shipment_id":s.id},status=201)
class ReturnAPI(APIView):
    def post(self,r):
        try:
            item=OrderItem.objects.get(pk=r.data["order_item_id"],order__customer=r.user,order__status="delivered")
            x=ReturnRequest.objects.create(order_item=item,customer=r.user,reason=r.data["reason"])
            return Response({"return_id":x.id,"status":x.status},status=201)
        except (KeyError,OrderItem.DoesNotExist):return Response({"error":"Eligible delivered item not found"},status=400)
class RefundAPI(APIView):
    permission_classes=[permissions.IsAdminUser]
    def post(self,r,pk):
        o=Order.objects.get(pk=pk);amount=Decimal(str(r.data["amount"]))
        if amount<=0 or amount>o.total:return Response({"error":"Invalid refund amount"},status=400)
        ref=Refund.objects.create(order=o,amount=amount,reason=r.data.get("reason","Admin refund request"))
        o.status="refund_pending";o.save()
        # Gateway refund API deliberately not fired until finance review/configuration.
        return Response({"refund_id":ref.id,"status":"requested","note":"Refund request recorded; gateway execution must be enabled after finance approval."},status=201)
class InvoiceAPI(APIView):
    def get(self,r,pk):
        o=Order.objects.get(pk=pk)
        if not r.user.is_staff and o.customer_id!=r.user.id:return Response(status=403)
        inv,created=Invoice.objects.get_or_create(order=o,defaults={"invoice_number":f"MSE-{timezone.now():%Y%m}-{o.id:06d}","buyer_details":o.shipping_address,"taxable_value":o.subtotal,"total":o.total})
        return Response({"invoice_number":inv.invoice_number,"taxable_value":str(inv.taxable_value),"tax_amount":str(inv.tax_amount),"total":str(inv.total),"note":"GST classification/rates and seller-of-record must be configured by a qualified tax professional."})
class AdminReport(APIView):
    permission_classes=[permissions.IsAdminUser]
    def get(self,r):
        return Response({"orders":Order.objects.count(),"gross_sales":str(Order.objects.filter(status__in=["paid","processing","shipped","delivered"]).aggregate(v=Sum("total"))["v"] or 0),"sellers":SellerProfile.objects.count(),"products":Product.objects.count(),"pending_payouts":str(SellerPayout.objects.filter(status="pending").aggregate(v=Sum("amount"))["v"] or 0)})
class Webhook(APIView):
    authentication_classes=[];permission_classes=[permissions.AllowAny]
    def post(self,r):
        secret=settings.RAZORPAY_WEBHOOK_SECRET;sig=r.headers.get("X-Razorpay-Signature","")
        expected=hmac.new(secret.encode(),r.body,hashlib.sha256).hexdigest()
        if not secret or not hmac.compare_digest(expected,sig):return HttpResponse(status=400)
        data=json.loads(r.body or b"{}");eid=r.headers.get("X-Razorpay-Event-Id") or str(uuid.uuid4())
        PaymentEvent.objects.get_or_create(event_id=eid,defaults={"event_type":data.get("event","unknown")})
        return HttpResponse(status=200)
