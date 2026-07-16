import logging

from fastapi import APIRouter, Depends, Request, status

from app.api.deps import rate_limit_dependency
from app.schemas.contact import ContactRequest, ContactResponse
from app.services.contact_service import ContactService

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
    _: None = Depends(rate_limit_dependency),
) -> ContactResponse:
    """
    Приём обращения из формы обратной связи.

    Args:
        payload: Валидированные данные формы.
        request: Входящий HTTP-запрос.

    Returns:
        Результат обработки с информацией о тональности и ответе AI.
    """
    client_ip = request.client.host if request.client else "unknown"
    logger.info(f"Contact form submitted from {client_ip}")
    service = ContactService()
    return await service.process(payload, client_ip)