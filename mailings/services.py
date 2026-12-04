import logging

from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone

from .models import Mailing, MailingAttempt

logger = logging.getLogger("mailings")


def send_mailing(mailing_id):
    """Отправляет рассылку всем получателям, пишет попытки."""
    try:
        mailing = Mailing.objects.get(pk=mailing_id)
    except Mailing.DoesNotExist:
        logger.warning(f"Рассылка #{mailing_id} не найдена — отправка отменена")
        return

    # Пересчитываем статус по времени — не зависим от того,
    # открывал ли кто-то страницу рассылки
    mailing.update_status()

    # Рассылка отключена менеджером — письма не отправляются
    if not mailing.is_enabled:
        logger.info(f"Рассылка #{mailing.pk} отключена менеджером — отправка отменена")
        return

    # Уже отработала — пропуск
    if mailing.status == Mailing.STATUS_COMPLETED:
        logger.info(f"Рассылка #{mailing.pk} уже завершена — пропуск")
        return

    now = timezone.now()
    if mailing.status != Mailing.STATUS_STARTED or not (
        mailing.start_time <= now <= mailing.end_time
    ):
        logger.info(f"Рассылка #{mailing.pk}: не время отправки — пропуск")
        return

    logger.info(
        f"Рассылка #{mailing.pk}: начало отправки, получателей: {mailing.recipients.count()}"
    )

    attempts = []
    existing_attempts = {
        a.recipient_id: a.status
        for a in MailingAttempt.objects.filter(mailing_id=mailing.pk)
    }

    for recipient in mailing.recipients.all():
        if existing_attempts.get(recipient.pk) == MailingAttempt.STATUS_SUCCESS:
            logger.info(f"Рассылка #{mailing.pk}: {recipient.email} — уже отправлено ранее, пропуск")
            continue

        try:
            send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient.email],
                fail_silently=False,
            )
            status = MailingAttempt.STATUS_SUCCESS
            server_response = "OK"
            logger.info(f"Рассылка #{mailing.pk}: {recipient.email} — отправлено")
        except Exception as e:
            status = MailingAttempt.STATUS_FAILURE
            server_response = str(e)
            logger.error(f"Рассылка #{mailing.pk}: {recipient.email} — ошибка: {e}")

        attempts.append(MailingAttempt(
            mailing=mailing,
            recipient=recipient,
            status=status,
            server_response=server_response,
        ))

    if attempts:
        MailingAttempt.objects.bulk_create(attempts)

    # Завершаем, если по КАЖДОМУ получателю есть хотя бы одна успешная попытка
    all_recipients = set(mailing.recipients.values_list("pk", flat=True))
    successful = set(
        MailingAttempt.objects
        .filter(mailing=mailing, status=MailingAttempt.STATUS_SUCCESS)
        .values_list("recipient_id", flat=True)
    )
    if all_recipients and all_recipients <= successful:
        mailing.status = Mailing.STATUS_COMPLETED
        mailing.save(update_fields=["status"])
        logger.info(f"Рассылка #{mailing.pk}: все письма доставлены, статус → Завершена")


def process_active_mailings():
    """Выбирает рассылки по временному окну и отправляет каждую."""
    now = timezone.now()
    mailings = Mailing.objects.filter(
        is_enabled=True,
        start_time__lte=now,
        end_time__gte=now,
    ).exclude(status=Mailing.STATUS_COMPLETED)
    logger.info(f"-----: рассылок в активном окне — {mailings.count()}")

    for mailing in mailings:
        send_mailing(mailing.pk)

