from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    version: str
    ai_available: bool
    smtp_enabled: bool
    timestamp: str