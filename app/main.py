from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse

from app import __version__
from app.api.health import router as health_router
from app.api.router import api_router
from app.core.config import get_settings
from app.core.container import AppContainer, build_container
from app.core.errors import AppError, EmptyDocumentError, IngestionError, LLMError, UnsupportedDocumentError, VectorStoreError
from app.core.logging import configure_logging


def create_app(container: AppContainer | None = None) -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    base_dir = Path(__file__).resolve().parent
    templates = Jinja2Templates(directory=str(base_dir / "templates"))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.container = container or build_container(settings)
        yield

    app = FastAPI(title=settings.app_name, version=__version__, lifespan=lifespan)
    app.mount("/static", StaticFiles(directory=str(base_dir / "static")), name="static")
    app.include_router(health_router)
    app.include_router(api_router)

    register_exception_handlers(app)

    @app.get("/")
    def root(request: Request):
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "service_name": settings.app_name,
                "version": settings.app_version,
                "environment": settings.app_env,
            },
        )

    return app


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError):
        status_code = 500
        if isinstance(exc, UnsupportedDocumentError):
            status_code = 415
        elif isinstance(exc, EmptyDocumentError):
            status_code = 400
        elif isinstance(exc, IngestionError):
            status_code = 400
        elif isinstance(exc, (LLMError, VectorStoreError)):
            status_code = 503

        return JSONResponse(status_code=status_code, content={"detail": str(exc), "code": exc.__class__.__name__})


app = create_app()
