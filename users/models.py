from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    email = models.EmailField(unique=True, verbose_name="Email")
    phone_number = models.CharField(
        max_length=15, verbose_name="Номер Телефона", blank=True, null=True, help_text="Введите номер телефона"
    )
    is_blocked = models.BooleanField("Заблокирован", default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Поьзователи"

    def __str__(self):
        return self.email
