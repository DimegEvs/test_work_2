import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from app.services.rate_limiter import RateLimiter


@pytest.fixture
def limiter():
    with TemporaryDirectory() as tmpdir:
        yield RateLimiter(
            max_requests=3,
            window_seconds=60,
            storage_dir=Path(tmpdir),
        )


def test_rate_limiter_allows_within_limit(limiter):
    assert limiter.check("1.2.3.4") is True
    assert limiter.check("1.2.3.4") is True
    assert limiter.check("1.2.3.4") is True


def test_rate_limiter_blocks_over_limit(limiter):
    for _ in range(3):
        limiter.check("1.2.3.4")
    assert limiter.check("1.2.3.4") is False


def test_rate_limiter_separate_keys(limiter):
    for _ in range(3):
        limiter.check("1.1.1.1")
    assert limiter.check("2.2.2.2") is True


def test_rate_limiter_persists_to_file(limiter):
    limiter.check("1.2.3.4")
    files = list(limiter._storage_dir.glob("*.json"))
    assert len(files) == 1
    data = json.loads(files[0].read_text())
    assert len(data) == 1


def test_rate_limiter_corrupted_file_treated_as_empty(limiter):
    file_path = limiter._get_file_path("1.2.3.4")
    file_path.write_text("not json")
    assert limiter.check("1.2.3.4") is True
