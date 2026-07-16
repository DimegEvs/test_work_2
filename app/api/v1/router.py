from fastapi import APIRouter

from app.api.v1.endpoints import contact, health, metrics

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(contact.router)
api_router.include_router(metrics.router)