from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.cache import cache
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import cache_control
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView

from mailings.forms import MailingForm, MessageForm, RecipientForm
from mailings.models import Mailing, MailingAttempt, Message, Recipient

from .services import send_mailing


@method_decorator(cache_control(max_age=60), name="dispatch")
class HomeView(LoginRequiredMixin, TemplateView):
    template_name = "mailings/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        def collect_stats():
            mailings = Mailing.objects.filter(owner=self.request.user)
            attempts = MailingAttempt.objects.filter(mailing__owner=self.request.user)

            total = mailings.count()
            active = mailings.filter(status=Mailing.STATUS_STARTED).count()
            success_count = attempts.filter(status=MailingAttempt.STATUS_SUCCESS).count()
            total_attempts = attempts.count()

            return {
                "total_mailings": total,
                "active_mailings": active,
                "unique_recipients": Recipient.objects.filter(owner=self.request.user)
                .values("email")
                .distinct()
                .count(),
                "success_rate": round(success_count / total_attempts * 100) if total_attempts else 0,
            }

        stats = cache.get_or_set(
            f"home_stats_{self.request.user.pk}",
            collect_stats,
            60,
        )

        context.update(stats)
        return context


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


class RecipientCreateView(OwnerAutoMixin, ObjectOwnerMixin, CreateView):
    model = Recipient
    form_class = RecipientForm
    template_name = "mailings/recipient_form.html"
    success_url = reverse_lazy("mailings:recipient_list")


class RecipientUpdateView(ObjectOwnerMixin, UpdateView):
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


# контроллер рассылки


class MailingListView(ListViewMixin, ListView):
    model = Mailing
    template_name = "mailings/mailing_list.html"
    context_object_name = "mailings"

    def get_queryset(self):
        queryset = super().get_queryset()
        for mailing in queryset:
            mailing.update_status()
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        u = self.request.user
        context["is_manager"] = u.is_superuser or u.groups.filter(name="managers").exists()
        return context


class MailingDetailView(ObjectOwnerMixin, DetailView):
    model = Mailing
    template_name = "mailings/mailing_detail.html"

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        obj.update_status()
        return obj


class MailingCreateView(OwnerAutoMixin, ObjectOwnerMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy("mailings:mailing_list")


class MailingUpdateView(ObjectOwnerMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.status != self.object.STATUS_CREATED:
            messages.error(request, "Редактировать можно только рассылку со статусом «Создана».")
            return redirect("mailings:mailing_detail", pk=self.object.pk)
        return super().dispatch(request, *args, **kwargs)


class MailingDeleteView(ObjectOwnerMixin, DeleteView):
    model = Mailing
    template_name = "mailings/mailing_confirm_delete.html"
    success_url = reverse_lazy("mailings:mailing_list")


class MailingToggleEnabledView(LoginRequiredMixin, View):
    """Отключение/включение рассылки — только менеджер или суперпользователь."""

    def post(self, request, pk, *args, **kwargs):
        if not (request.user.is_superuser or request.user.groups.filter(name="managers").exists()):
            raise Http404("Недостаточно прав")

        mailing = get_object_or_404(Mailing, pk=pk)

        if mailing.status == Mailing.STATUS_COMPLETED:
            messages.error(
                request,
                "Завершённую рассылку отключать не нужно — она уже отработала.",
            )
            return redirect("mailings:mailing_list")

        mailing.is_enabled = not mailing.is_enabled
        mailing.save(update_fields=["is_enabled"])

        state = "включена" if mailing.is_enabled else "отключена"
        messages.success(request, f"Рассылка #{mailing.pk} {state}.")
        return redirect("mailings:mailing_list")


# контроллер отправки


class MailingSendView(View):
    def post(self, request, pk, *args, **kwargs):
        mailing = get_object_or_404(Mailing, pk=pk, owner=request.user)

        # Проверка временного окна: отправка разрешена только между start_time и end_time
        now = timezone.now()
        if not (mailing.start_time <= now <= mailing.end_time):
            messages.error(
                request,
                f"Отправка невозможна: текущее время ({now:%d.%m.%Y %H:%M}) "
                f"не входит в окно рассылки "
                f"({mailing.start_time:%d.%m.%Y %H:%M} — {mailing.end_time:%d.%m.%Y %H:%M}).",
            )
            return redirect("mailings:mailing_detail", pk=mailing.pk)

        send_mailing(mailing.pk)

        # Считаем результаты
        attempts = mailing.attempts.all()
        total = attempts.count()
        success_count = attempts.filter(status=MailingAttempt.STATUS_SUCCESS).count()
        error_count = total - success_count

        if error_count == 0:
            messages.success(request, f"Рассылка успешно отправлена всем {total} получателям.")
        elif success_count > 0:
            messages.warning(
                request, f"Частичный успех: {success_count} отправлено, {error_count} с ошибкой. Проверьте логи."
            )
        else:
            messages.error(request, f"Не удалось отправить ни одного письма ({error_count} ошибок). Проверьте логи.")

        return redirect("mailings:mailing_detail", pk=mailing.pk)

    # контроллер отчетов

@method_decorator(cache_control(max_age=60), name="dispatch")
class ReportsView(LoginRequiredMixin, TemplateView):
    template_name = "mailings/reports.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        mailings = Mailing.objects.filter(owner=self.request.user).annotate(
            total=Count("attempts"),
            success=Count("attempts", filter=Q(attempts__status=MailingAttempt.STATUS_SUCCESS)),
            failed=Count("attempts", filter=Q(attempts__status=MailingAttempt.STATUS_FAILURE)),
        )

        rows = []
        for m in mailings:
            delivery_rate = round(m.success / m.total * 100) if m.total else 0
            rows.append(
                {
                    "id": m.pk,
                    "message": m.message.subject,
                    "recipients": m.recipients.count(),
                    "total": m.total,
                    "success": m.success,
                    "failed": m.failed,
                    "rate": delivery_rate,
                    "status": m.status,
                }
            )

        context["report_data"] = rows
        return context
