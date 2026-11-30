from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import UpdateView, ListView
from django.views import View
from django.views.generic.edit import CreateView
from .forms import UserRegisterForm, UserProfileForm
from django.core.mail import send_mail

from .models import User

class RegisterView(CreateView):
    template_name = 'users/register.html'
    form_class = UserRegisterForm
    success_url = reverse_lazy('mailings:home')

    def form_valid(self, form):
        response = super().form_valid(form)
        email = form.cleaned_data.get('email')
        subject = 'Добро пожаловать!'
        message = f'Здравствуйте, {self.object.username}!\n\nСпасибо за регистрацию на нашем сайте.'
        from_email = settings.DEFAULT_FROM_EMAIL
        #send_mail(subject, message, from_email, [email], fail_silently=False)
        login(self.request, self.object)
        return response

class UserUpdateView(LoginRequiredMixin, UpdateView):
    template_name = 'users/profile_edit.html'
    form_class = UserProfileForm
    success_url = reverse_lazy('mailings:home')

    def get_object(self, queryset=None):
        return self.request.user

class ManagerRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("users:login")
        if not (request.user.is_superuser or request.user.groups.filter(name="managers").exists()):
            raise Http404("Доступ только для менеджеров")
        return super().dispatch(request, *args, **kwargs)


class UserListView(ManagerRequiredMixin, ListView):
    model = User
    template_name = "users/user_list.html"
    context_object_name = "users"

class UserBlockView(ManagerRequiredMixin, View):
    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user.is_superuser:
            raise Http404("Нельзя блокировать суперпользователя")
        user.is_active = not user.is_active  # блокировка/разблокировка
        user.save()
        return redirect("users:user_list")