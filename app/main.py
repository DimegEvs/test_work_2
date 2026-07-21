import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from app.api.v1.router import api_router
from app.config import settings
from app.core.cors import setup_cors
from app.core.exception_handlers import register_exception_handlers
from app.core.logging_config import setup_logging
from app.db.base import Base
from app.db.database import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Жизненный цикл приложения: запуск и остановка.
    """
    setup_logging(settings.log_path, debug=settings.debug)
    logger = logging.getLogger("app.main")
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")

    for dir_path in [settings.log_path, settings.metrics_path, settings.rate_limit_path]:
        dir_path.mkdir(parents=True, exist_ok=True)
        logger.debug(f"Ensured directory: {dir_path}")


    logger.info(
        f"Startup complete | AI enabled: {settings.openai_configured} | "
        f"SMTP enabled: {settings.smtp_enabled}"
    )

    yield

    logger.info(f"Shutting down {settings.app_name}")


def create_app() -> FastAPI:
    """
    Фабрика приложения: создаёт и настраивает экземпляр FastAPI.
    """
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "REST API for a contact/feedback form with email notifications, "
            "AI-powered sentiment analysis, rate limiting, and request logging."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    setup_cors(app)
    register_exception_handlers(app)
    app.include_router(api_router)

    frontend_path = settings.base_dir / "frontend" / "index.html"

    @app.get("/", include_in_schema=False)
    async def serve_frontend():  # type: ignore[override]
        if not frontend_path.exists():
            raise HTTPException(status_code=404, detail="Frontend not found")
        return FileResponse(path=frontend_path, media_type="text/html")

    return app


app = create_app()
