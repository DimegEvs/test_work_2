from pydantic import BaseModel, Field


class MetricsResponse(BaseModel):
    total_requests: int = 0
    by_status: dict[str, int] = Field(default_factory=dict)
    by_sentiment: dict[str, int] = Field(default_factory=dict)
    last_24h_count: int = 0
    last_request_at: str | None = None
    ai_available_count: int = 0
    ai_fallback_count: int = 0