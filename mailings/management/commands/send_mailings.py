from django.core.management.base import BaseCommand

from mailings.services import process_active_mailings


class Command(BaseCommand):
    help = "Отправка всех активных на текущий момент рассылок"

    def handle(self, *args, **options):
        process_active_mailings()
        self.stdout.write(self.style.SUCCESS("Обработка активных рассылок завершена"))
