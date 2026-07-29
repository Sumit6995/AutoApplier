"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.routes import applications, auth, jobs, resumes
from api.routes.auth import login_alias
from database.session import init_db
from services.scheduler import start_scheduler, stop_scheduler
from utils.config import get_settings
from utils.exceptions import AppError
from utils.logging import get_logger, setup_logging

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(settings.debug)
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.resume_dir).mkdir(parents=True, exist_ok=True)
    try:
        await init_db()
        logger.info("database_ready")
    except Exception as exc:  # noqa: BLE001
        logger.error("database_init_failed", error=str(exc))
    start_scheduler()
    yield
    stop_scheduler()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=(
            "AI Job Application Agent — searches jobs, matches resumes, "
            "generates materials, and assists apply with human confirmation. "
            "Does not bypass CAPTCHA or violate portal Terms of Service."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    app.include_router(login_alias)
    app.include_router(auth.router)
    app.include_router(jobs.router)
    app.include_router(resumes.router)
    app.include_router(applications.router)

    @app.get("/health")
    async def health():
        return {"status": "ok", "app": settings.app_name}

    return app


app = create_app()
