from fastapi import APIRouter, Depends

from app.core.config import Settings
from app.core.container import AppContainer
from app.core.dependencies import get_container
from app.models.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(container: AppContainer = Depends(get_container)) -> HealthResponse:
    settings: Settings = container.settings
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        vector_store="chroma",
    )
