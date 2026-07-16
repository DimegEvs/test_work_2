import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.ai_client import AIClient
from app.integrations.email_client import EmailClient
from app.schemas.contact import ContactRequest, ContactResponse
from app.services import ContactService, LogService, MetricsService

logger = logging.getLogger(__name__)


class ContactHandler:
    """
    Обработчик бизнес-логики формы обратной связи.

    Оркестрирует: AI-анализ → email-уведомления → запись в БД → логирование → метрики.
    Всё выполняется в рамках одной ACID-транзакции.
    """

    async def process(
        self, session: AsyncSession, payload: ContactRequest, client_ip: str
    ) -> ContactResponse:
        """
        Полная обработка обращения.

        Args:
            session: Асинхронная сессия БД.
            payload: Валидированные данные формы.
            client_ip: IP-адрес клиента.

        Returns:
            Результат обработки с тональностью, AI-ответом и предупреждениями.
        """
        ai = AIClient()
        email = EmailClient()
        warnings: list[str] = []

        sentiment, ai_used = await ai.analyze_sentiment(payload.comment)
        ai_reply, reply_used = await ai.generate_reply(payload.name, payload.comment)

        if not ai_used:
            warnings.append("AI sentiment analysis unavailable")
        if not reply_used:
            warnings.append("AI reply generation unavailable")

        owner_sent = await email.send_owner_email(
            payload.name, payload.email, payload.phone, payload.comment, sentiment
        )
        user_sent = await email.send_user_copy(payload.name, payload.email, ai_reply)

        if not owner_sent:
            warnings.append("Owner email notification failed")
        if not user_sent:
            warnings.append("User copy email failed")

        await ContactService.create_contact(
            session,
            commit=False,
            name=payload.name,
            phone=payload.phone,
            email=payload.email,
            comment=payload.comment,
            sentiment=sentiment,
            ai_reply=ai_reply,
            client_ip=client_ip,
            warnings="; ".join(warnings) if warnings else None,
        )

        await LogService.save_log(
            session,
            commit=False,
            client_ip=client_ip,
            method="POST",
            path="/api/contact",
            status_code=200,
            ai_sentiment=sentiment,
            ai_available=ai_used,
            email_sent=owner_sent and user_sent,
        )

        await MetricsService.increment_counter(session, "total_requests", commit=False)
        await MetricsService.increment_counter(session, "status:200", commit=False)
        await MetricsService.increment_counter(session, f"sentiment:{sentiment}", commit=False)
        await MetricsService.increment_counter(
            session, "ai_available" if ai_used else "ai_fallback", commit=False
        )

        await session.commit()

        logger.info(f"Contact processed for {payload.email} from {client_ip}")

        return ContactResponse(
            status="ok",
            message="Your request has been received",
            sentiment=sentiment,
            ai_reply=ai_reply,
            warnings=warnings,
        )
