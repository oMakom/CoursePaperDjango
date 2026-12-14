from django.urls import path

from mailings.apps import MailingsConfig

from .views import (HomeView, MailingCreateView, MailingDeleteView, MailingDetailView, MailingListView,
                    MailingSendView, MailingToggleEnabledView, MailingUpdateView, MessageCreateView, MessageDeleteView,
                    MessageListView, MessageUpdateView, RecipientCreateView, RecipientDeleteView, RecipientListView,
                    RecipientUpdateView, ReportsView)

app_name = MailingsConfig.name

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    # получатели рассылок
    path("recipients/", RecipientListView.as_view(), name="recipient_list"),
    path("recipients/create/", RecipientCreateView.as_view(), name="recipient_create"),
    path("recipients/<int:pk>/edit/", RecipientUpdateView.as_view(), name="recipient_update"),
    path("recipients/<int:pk>/delete/", RecipientDeleteView.as_view(), name="recipient_delete"),
    # сообщения рассылок
    path("messages/", MessageListView.as_view(), name="message_list"),
    path("messages/create/", MessageCreateView.as_view(), name="message_create"),
    path("messages/<int:pk>/edit/", MessageUpdateView.as_view(), name="message_update"),
    path("messages/<int:pk>/delete/", MessageDeleteView.as_view(), name="message_delete"),
    # рассылки
    path("mailings/", MailingListView.as_view(), name="mailing_list"),
    path("mailings/create/", MailingCreateView.as_view(), name="mailing_create"),
    path("mailings/<int:pk>/", MailingDetailView.as_view(), name="mailing_detail"),
    path("mailings/<int:pk>/edit/", MailingUpdateView.as_view(), name="mailing_update"),
    path("mailings/<int:pk>/delete/", MailingDeleteView.as_view(), name="mailing_delete"),
    path("<int:pk>/send/", MailingSendView.as_view(), name="mailing_send"),
    path("mailings/<int:pk>/toggle/", MailingToggleEnabledView.as_view(), name="mailing_toggle"),
    # отчет
    path("reports/", ReportsView.as_view(), name="reports"),
]
