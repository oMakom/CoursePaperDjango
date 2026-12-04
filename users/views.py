from django.conf import settings
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    PasswordResetView, PasswordResetDoneView,
    PasswordResetConfirmView, PasswordResetCompleteView,
)
from django.http import Http404
from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, get_object_or_404
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes, force_str
from django.urls import reverse_lazy, reverse
from django.views.generic import UpdateView, ListView
from django.views import View
from django.views.generic.edit import CreateView
from .forms import UserRegisterForm, UserProfileForm
from django.core.mail import send_mail

from .models import User

class RegisterView(CreateView):
    template_name = 'users/register.html'
    form_class = UserRegisterForm
    success_url = reverse_lazy('users:login')

    def form_valid(self, form):
        # Пользователь создаётся НЕактивным, пока не подтвердит email
        user = form.save(commit=False)
        user.is_active = False
        user.save()

        # Ссылка с uid + одноразовым токеном
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        verify_url = self.request.build_absolute_uri(
            reverse('users:email_verify', kwargs={'uidb64': uid, 'token': token})
        )

        subject = 'Подтвердите email'
        message = (
            f'Здравствуйте, {user.username}!\n\n'
            'Чтобы подтвердить email и активировать аккаунт, перейдите по ссылке:\n'
            f'{verify_url}'
        )
        send_mail(
            subject, message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )

        messages.success(
            self.request,
            'Аккаунт создан! Письмо с подтверждением отправлено на вашу почту.'
        )
        return redirect('users:login')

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

class EmailVerifyView(View):
    """Подтверждение email по одноразовой ссылке."""

    def get(self, request, uidb64, token):
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
        except (User.DoesNotExist, ValueError, TypeError):
            raise Http404("Ссылка недействительна")

        if not default_token_generator.check_token(user, token):
            raise Http404("Ссылка недействительна или устарела")

        user.is_active = True
        user.save()
        login(request, user)
        messages.success(request, 'Email подтверждён — добро пожаловать!')
        return redirect('mailings:home')

class ResetPasswordView(PasswordResetView):
    template_name = 'users/password_reset_form.html'
    email_template_name = 'users/password_reset_email.html'
    success_url = reverse_lazy('users:password_reset_done')