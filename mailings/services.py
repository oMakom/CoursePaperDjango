import logging

from django.core.mail import send_mail
from django.conf import settings

from .models import Mailing, MailingAttempt

logger = logging.getLogger("mailings")


def send_mailing(mailing_id):
    """Отправляет рассылку всем получателям, пишет попытки."""
    try:
        mailing = Mailing.objects.get(pk=mailing_id, status=Mailing.STATUS_STARTED)
    except Mailing.DoesNotExist:
        logger.warning(f"Рассылка #{mailing_id} не найдена или не запущена — отправка отменена")
        return

    logger.info(f"Рассылка #{mailing.pk}: начало отправки, получателей: {mailing.recipients.count()}")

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

    if attempts and all(a.status == MailingAttempt.STATUS_SUCCESS for a in attempts):
        mailing.status = Mailing.STATUS_COMPLETED
        mailing.save(update_fields=["status"])
        logger.info(f"Рассылка #{mailing.pk}: все письма доставлены, статус → Завершена")