import os

from django.apps import AppConfig


class MailingsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "mailings"

    def ready(self):
        # Защита от двойного запуска: runserver поднимает два процесса,
        # планировщик должен стартовать только в основном (RUN_MAIN)
        if os.environ.get("RUN_MAIN") != "true":
            return

        from apscheduler.schedulers.background import BackgroundScheduler
        from django_apscheduler import util
        from django_apscheduler.jobstores import DjangoJobStore

        from .services import process_active_mailings

        scheduler = BackgroundScheduler(timezone="Europe/Moscow")
        scheduler.add_jobstore(DjangoJobStore(), "default")

        scheduler.add_job(
            util.close_old_connections(process_active_mailings),
            trigger="interval",
            minutes=1,
            id="process_active_mailings",
            replace_existing=True,
        )

        scheduler.start()
        print("Планировщик APScheduler запущен!")
