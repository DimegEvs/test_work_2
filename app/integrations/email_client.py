import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import aiosmtplib

from app.config import settings

logger = logging.getLogger(__name__)


class EmailClient:
    """
    Клиент отправки email-уведомлений через SMTP.

    Отправляет письмо владельцу сайта и копию пользователю.
    При ошибке логирует предупреждение, но не прерывает обработку.
    """

    async def send_owner_email(
        self, name: str, email: str, phone: str, comment: str, sentiment: str | None
    ) -> bool:
        """
        Отправка уведомления владельцу сайта.

        Args:
            name: Имя пользователя.
            email: Email пользователя.
            phone: Телефон пользователя.
            comment: Текст комментария.
            sentiment: Результат анализа тональности.

        Returns:
            True если письмо отправлено, False при ошибке.
        """
        subject = f"Новое обращение от {name}"
        body = (
            f"<h2>Новое обращение из формы обратной связи</h2>"
            f"<p><b>Имя:</b> {name}</p>"
            f"<p><b>Email:</b> {email}</p>"
            f"<p><b>Телефон:</b> {phone}</p>"
            f"<p><b>Тональность:</b> {sentiment or 'не определена'}</p>"
            f"<p><b>Комментарий:</b></p>"
            f"<blockquote>{comment}</blockquote>"
        )
        return await self._send(settings.owner_email, subject, body)

    async def send_user_copy(
        self, name: str, email: str, ai_reply: str | None
    ) -> bool:
        """
        Отправка копии ответа пользователю.

        Args:
            name: Имя пользователя.
            email: Email пользователя.
            ai_reply: Сгенерированный AI-ответ.

        Returns:
            True если письмо отправлено, False при ошибке.
        """
        subject = "Спасибо за ваше обращение"
        body = (
            f"<h2>Здравствуйте, {name}!</h2>"
            f"<p>Мы получили ваше обращение и уже работаем над ним.</p>"
            f"<p><b>Наш ответ:</b></p>"
            f"<blockquote>{ai_reply or 'Мы свяжемся с вами в ближайшее время.'}</blockquote>"
        )
        return await self._send(email, subject, body)

    async def _send(self, to: str, subject: str, body: str) -> bool:
        """
        Внутренний метод отправки письма.

        Args:
            to: Адрес получателя.
            subject: Тема письма.
            body: HTML-тело письма.

        Returns:
            True если отправлено, False при ошибке.
        """
        if not settings.smtp_enabled:
            logger.warning("SMTP not configured — email skipped")
            return False

        message = MIMEMultipart("alternative")
        message["From"] = settings.email_from
        message["To"] = to
        message["Subject"] = subject
        message.attach(MIMEText(body, "html", "utf-8"))

        try:
            await aiosmtplib.send(
                message,
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                username=settings.smtp_username,
                password=settings.smtp_password,
                start_tls=settings.smtp_use_tls,
            )
            logger.info(f"Email sent to {to}")
            return True
        except Exception as e:
            logger.warning(f"Email send failed to {to}: {e}")
            return False
