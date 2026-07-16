import logging

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import rate_limit_dependency
from app.db.database import get_db
from app.handlers.contact_handler import ContactHandler
from app.schemas.contact import ContactRequest, ContactResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["contact"])

RESPONSES = {
    422: {"description": "Validation error"},
    429: {"description": "Rate limit exceeded"},
    500: {"description": "Internal server error"},
}


@router.post(
    "/contact",
    response_model=ContactResponse,
    status_code=status.HTTP_200_OK,
    responses=RESPONSES,
)
async def submit_contact(
    payload: ContactRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit_dependency),
) -> ContactResponse:
    """
    Приём обращения из формы обратной связи.

    Args:
        payload: Валидированные данные формы.
        request: Входящий HTTP-запрос.
        session: Асинхронная сессия БД.

    Returns:
        Результат обработки с информацией о тональности и ответе AI.
    """
    client_ip = request.client.host if request.client else "unknown"
    logger.info(f"Contact form submitted from {client_ip}")
    handler = ContactHandler()
    return await handler.process(session, payload, client_ip)