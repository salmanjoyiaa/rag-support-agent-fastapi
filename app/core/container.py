from dataclasses import dataclass

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel

from app.core.config import Settings
from app.services.dashboard_service import DashboardService
from app.services.document_service import DocumentService
from app.services.feedback_service import FeedbackService
from app.services.llm_service import build_chat_model, build_embeddings
from app.services.rag_service import RAGService
from app.vectorstore.base import VectorStore
from app.vectorstore.chroma_store import ChromaVectorStore


@dataclass(slots=True)
class AppContainer:
    settings: Settings
    embeddings: Embeddings
    chat_model: BaseChatModel
    vector_store: VectorStore
    document_service: DocumentService
    rag_service: RAGService
    feedback_service: FeedbackService
    dashboard_service: DashboardService


def build_container(settings: Settings) -> AppContainer:
    embeddings = build_embeddings(settings)
    chat_model = build_chat_model(settings)
    vector_store = ChromaVectorStore(settings=settings, embeddings=embeddings)
    document_service = DocumentService(settings=settings)
    feedback_service = FeedbackService(settings=settings)
    dashboard_service = DashboardService(settings=settings, vector_store=vector_store)
    rag_service = RAGService(vector_store=vector_store, chat_model=chat_model, default_top_k=settings.default_top_k)
    return AppContainer(
        settings=settings,
        embeddings=embeddings,
        chat_model=chat_model,
        vector_store=vector_store,
        document_service=document_service,
        rag_service=rag_service,
        feedback_service=feedback_service,
        dashboard_service=dashboard_service,
    )
