from fastapi import APIRouter

from app.api.dashboard import router as dashboard_router
from app.api.chat import router as chat_router
from app.api.documents import router as documents_router
from app.api.feedback import router as feedback_router

api_router = APIRouter()
api_router.include_router(dashboard_router)
api_router.include_router(documents_router)
api_router.include_router(chat_router)
api_router.include_router(feedback_router)
