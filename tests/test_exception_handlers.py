import json
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exception_handlers import register_exception_handlers
from app.core.exceptions import AppException, RateLimitError


@pytest.fixture
def app_with_handlers():
    app = FastAPI()
    register_exception_handlers(app)
    return app


@pytest.fixture
def mock_request():
    request = MagicMock(spec=Request)
    request.url.path = "/api/contact"
    return request


class TestAppExceptionHandler:
    @pytest.mark.asyncio
    async def test_returns_custom_status_code(self, app_with_handlers, mock_request):
        exc = AppException("Something wrong")
        handler = app_with_handlers.exception_handlers[AppException]
        response = await handler(mock_request, exc)
        assert isinstance(response, JSONResponse)
        assert response.status_code == 500

    @pytest.mark.asyncio
    async def test_returns_detail_in_body(self, app_with_handlers, mock_request):
        exc = AppException("Custom error message")
        handler = app_with_handlers.exception_handlers[AppException]
        response = await handler(mock_request, exc)
        data = json.loads(response.body)
        assert data["detail"] == "Custom error message"
        assert data["status_code"] == 500

    @pytest.mark.asyncio
    async def test_returns_default_detail_when_none(self, app_with_handlers, mock_request):
        exc = AppException()
        handler = app_with_handlers.exception_handlers[AppException]
        response = await handler(mock_request, exc)
        data = json.loads(response.body)
        assert data["detail"] == "Internal server error"


class TestRateLimitErrorHandler:
    @pytest.mark.asyncio
    async def test_returns_429(self, app_with_handlers, mock_request):
        exc = RateLimitError()
        handler = app_with_handlers.exception_handlers[AppException]
        response = await handler(mock_request, exc)
        assert response.status_code == 429


class TestUnhandledExceptionHandler:
    @pytest.mark.asyncio
    async def test_returns_500(self, app_with_handlers, mock_request):
        exc = ValueError("unexpected")
        handler = app_with_handlers.exception_handlers[Exception]
        response = await handler(mock_request, exc)
        assert response.status_code == 500

    @pytest.mark.asyncio
    async def test_masks_exception_detail(self, app_with_handlers, mock_request):
        exc = RuntimeError("secret internal info")
        handler = app_with_handlers.exception_handlers[Exception]
        response = await handler(mock_request, exc)
        data = json.loads(response.body)
        assert data["detail"] == "Internal server error"
        assert "secret" not in data["detail"]
