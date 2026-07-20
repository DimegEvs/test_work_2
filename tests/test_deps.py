import pytest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock

from app.api.deps import rate_limit_dependency
from app.core.exceptions import RateLimitError
from app.services.rate_limiter import RateLimiter


@pytest.fixture
def tmp_limiter():
    with TemporaryDirectory() as tmpdir:
        yield RateLimiter(
            max_requests=2,
            window_seconds=60,
            storage_dir=Path(tmpdir),
        )


@pytest.fixture
def mock_request():
    request = MagicMock()
    request.client.host = "192.168.1.1"
    return request


@pytest.mark.asyncio
async def test_rate_limit_dependency_allows_within_limit(mock_request, tmp_limiter, monkeypatch):
    monkeypatch.setattr(
        "app.api.deps.RateLimiter",
        lambda **kwargs: tmp_limiter,
    )

    await rate_limit_dependency(mock_request)
    await rate_limit_dependency(mock_request)


@pytest.mark.asyncio
async def test_rate_limit_dependency_raises_when_exceeded(mock_request, tmp_limiter, monkeypatch):
    monkeypatch.setattr(
        "app.api.deps.RateLimiter",
        lambda **kwargs: tmp_limiter,
    )

    await rate_limit_dependency(mock_request)
    await rate_limit_dependency(mock_request)

    with pytest.raises(RateLimitError):
        await rate_limit_dependency(mock_request)


@pytest.mark.asyncio
async def test_rate_limit_dependency_unknown_client(monkeypatch):
    request = MagicMock()
    request.client = None

    with TemporaryDirectory() as tmpdir:
        limiter = RateLimiter(max_requests=1, window_seconds=60, storage_dir=Path(tmpdir))
        monkeypatch.setattr("app.api.deps.RateLimiter", lambda **kwargs: limiter)
        await rate_limit_dependency(request)
