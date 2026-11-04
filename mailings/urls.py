from django.urls import path
from mailings.apps import MailingsConfig
#from .views import (
#    ProductsListView,
#)

app_name = MailingsConfig.name


urlpatterns = [
    #path("", ProductsListView.as_view(), name="home"),
    #path("contacts/", ContactTemplateView.as_view(), name="contacts"),
    #path("products/<int:pk>/", ProductDetailView.as_view(), name="product_detail"),
    #path("category/<int:category_id>/", CategoryProductsListView.as_view(), name="category_products"),
]
