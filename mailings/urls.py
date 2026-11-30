from django.urls import path
from mailings.apps import MailingsConfig
from .views import HomeView, RecipientListView, RecipientCreateView, RecipientUpdateView, RecipientDeleteView

app_name = MailingsConfig.name


urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    #получатели рассылок
    path("recipients/", RecipientListView.as_view(), name="recipient_list"),
    path("recipients/create/", RecipientCreateView.as_view(), name="recipient_create"),
    path("recipients/<int:pk>/edit/", RecipientUpdateView.as_view(), name="recipient_update"),
    path("recipients/<int:pk>/delete/", RecipientDeleteView.as_view(), name="recipient_delete"),

    #path("contacts/", ContactTemplateView.as_view(), name="contacts"),
    #path("products/<int:pk>/", ProductDetailView.as_view(), name="product_detail"),
    #path("category/<int:category_id>/", CategoryProductsListView.as_view(), name="category_products"),
]
