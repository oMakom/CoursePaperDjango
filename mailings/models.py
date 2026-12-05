from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Recipient(models.Model):
    """Получатель рассылки"""

    email = models.EmailField(unique=True, verbose_name="Email")
    full_name = models.CharField("Ф. И. О.", max_length=150)
    comment = models.TextField("Комментарий", blank=True, null=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recipients",
        verbose_name="Владелец",
    )

    def __str__(self):
        return f"{self.full_name} ({self.email})"

    class Meta:
        verbose_name = "Получатель"
        verbose_name_plural = "Получатели"
        ordering = ["email"]


class Message(models.Model):
    """Сообщение"""

    subject = models.CharField("Тема письма", max_length=200)
    body = models.TextField("Тело письма")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name="Владелец",
    )

    def __str__(self):
        return self.subject

    class Meta:
        verbose_name = "Сообщение"
        verbose_name_plural = "Сообщения"
        ordering = ["subject"]


class Mailing(models.Model):
    """Рассылка"""

    STATUS_CREATED = "Создана"
    STATUS_STARTED = "Запущена"
    STATUS_COMPLETED = "Завершена"

    STATUS_CHOICES = [
        (STATUS_CREATED, "Создана"),
        (STATUS_STARTED, "Запущена"),
        (STATUS_COMPLETED, "Завершена"),
    ]

    start_time = models.DateTimeField("Дата и время начала отправки")
    end_time = models.DateTimeField("Дата и время окончания отправки")
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_CREATED,
    )
    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name="mailings",
        verbose_name="Сообщение",
    )
    recipients = models.ManyToManyField(
        Recipient,
        related_name="mailings",
        verbose_name="Получатели",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mailings",
        verbose_name="Владелец",
    )
    is_enabled = models.BooleanField("Активна", default=True)

    def update_status(self):
        """Обновляет статус по времени, но только вперёд по жизненному циклу.

        «Завершена» — финальный статус: её может поставить только отправка
        (планировщик или ручной запуск), временем она не перезаписывается.
        """
        now = timezone.now()

        # Создана -> Запущена: наступило время старта
        if self.status == self.STATUS_CREATED and now >= self.start_time:
            self.status = self.STATUS_STARTED
            self.save(update_fields=["status"])

        # Запущена -> Завершена: окно истекло.
        elif self.status == self.STATUS_STARTED and now > self.end_time:
            self.status = self.STATUS_COMPLETED
            self.save(update_fields=["status"])

        return self.status

    def __str__(self):
        return f"Рассылка #{self.pk} ({self.status})"

    def clean(self):
        """Валидация дат: start_time не в прошлом и start_time < end_time."""
        now = timezone.now()
        if self.start_time <= now:
            raise ValidationError({"start_time": "Дата начала не может быть в прошлом."})
        if self.start_time >= self.end_time:
            raise ValidationError(
                {
                    "start_time": "Дата начала должна быть раньше даты окончания.",
                    "end_time": "Дата окончания должна быть позже даты начала.",
                }
            )

    class Meta:
        verbose_name = "Рассылка"
        verbose_name_plural = "Рассылки"
        ordering = ["-start_time"]


class MailingAttempt(models.Model):
    """Попытка отправки письма конкретному получателю"""

    STATUS_SUCCESS = "Успешно"
    STATUS_FAILURE = "Не успешно"

    STATUS_CHOICES = [
        (STATUS_SUCCESS, "Успешно"),
        (STATUS_FAILURE, "Не успешно"),
    ]

    attempt_time = models.DateTimeField("Дата и время попытки", auto_now_add=True)
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_SUCCESS,
    )
    server_response = models.TextField(
        "Ответ почтового сервера",
        blank=True,
        null=True,
        help_text="Ответ SMTP-сервера: при успехе — 'OK', при ошибке — текст ошибки",
    )
    mailing = models.ForeignKey(
        Mailing,
        on_delete=models.CASCADE,
        related_name="attempts",
        verbose_name="Рассылка",
    )
    recipient = models.ForeignKey(
        Recipient,
        on_delete=models.CASCADE,
        related_name="attempts",
        verbose_name="Получатель",
    )

    def __str__(self):
        return f"{self.recipient.email} — {self.status} ({self.attempt_time:%d.%m.%Y %H:%M})"

    class Meta:
        verbose_name = "Попытка рассылки"
        verbose_name_plural = "Попытки рассылок"
        ordering = ["-attempt_time"]
