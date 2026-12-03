from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Product, SellerInvite
class ProductSerializer(serializers.ModelSerializer):
    seller_name=serializers.CharField(source="seller.store_name",read_only=True)
    class Meta:
        model=Product; fields=["id","name","description","price","stock","image_url","seller_name"]
class RegisterSerializer(serializers.Serializer):
    username=serializers.CharField(); email=serializers.EmailField(); password=serializers.CharField(min_length=12,write_only=True)
    def validate(self,d):
        if User.objects.filter(username=d["username"]).exists(): raise serializers.ValidationError("Username exists")
        if User.objects.filter(email__iexact=d["email"]).exists(): raise serializers.ValidationError("Email exists")
        return d
