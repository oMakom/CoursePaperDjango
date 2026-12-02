from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.urls import reverse_lazy
from django.views.generic import TemplateView, ListView, CreateView, UpdateView, DeleteView
from mailings.models import Recipient, Message
from mailings.forms import RecipientForm, MessageForm
from django.views import View


class HomeView(TemplateView):
    template_name = "mailings/home.html"

class ListViewMixin(LoginRequiredMixin, View):
    """Для списков: менеджер видит всё"""
    permission_group = "managers"

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or user.groups.filter(name=self.permission_group).exists():
            return self.model.objects.all()
        return self.model.objects.filter(owner=user)

class ObjectOwnerMixin(LoginRequiredMixin):
    """свои записи — любой вошедший, чужие — только superuser."""

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.owner != self.request.user and not self.request.user.is_superuser:
            raise Http404("Нет доступа к этой записи")
        return obj

class OwnerAutoMixin:
    """Назначает владельца при создании записи."""

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)

class RecipientListView(ListViewMixin, ListView):
    model = Recipient
    template_name = "mailings/recipient_list.html"
    context_object_name = "recipients"


class RecipientCreateView(ObjectOwnerMixin, CreateView):
    model = Recipient
    form_class = RecipientForm
    template_name = "mailings/recipient_form.html"
    success_url = reverse_lazy("mailings:recipient_list")


class RecipientUpdateView(OwnerAutoMixin,ObjectOwnerMixin, UpdateView):
    model = Recipient
    form_class = RecipientForm
    template_name = "mailings/recipient_form.html"
    success_url = reverse_lazy("mailings:recipient_list")


class RecipientDeleteView(ObjectOwnerMixin, DeleteView):
    model = Recipient
    template_name = "mailings/recipient_confirm_delete.html"
    success_url = reverse_lazy("mailings:recipient_list")

# Контроллеры для собщений

class MessageListView(ListViewMixin, ListView):
    model = Message
    template_name = "mailings/message_list.html"
    context_object_name = "messages"


class MessageCreateView(OwnerAutoMixin, ObjectOwnerMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")


class MessageUpdateView(ObjectOwnerMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")


class MessageDeleteView(ObjectOwnerMixin, DeleteView):
    model = Message
    template_name = "mailings/message_confirm_delete.html"
    success_url = reverse_lazy("mailings:message_list")
    