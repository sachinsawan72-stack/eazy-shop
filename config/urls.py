from django.contrib import admin
from django.urls import path,include
from django.views.generic import TemplateView
urlpatterns=[path("admin/",admin.site.urls),path("api/",include("marketplace.urls")),path("account/",TemplateView.as_view(template_name="account.html")),path("seller/",TemplateView.as_view(template_name="seller.html")),path("dashboard/",TemplateView.as_view(template_name="dashboard.html")),path("",TemplateView.as_view(template_name="index.html"))]
