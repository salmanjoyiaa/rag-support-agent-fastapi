from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.container import AppContainer
from app.main import create_app
from app.models.document import DocumentChunk, RetrievedChunk
from app.services.dashboard_service import DashboardService
from app.services.document_service import DocumentService
from app.services.embeddings_service import HashingEmbeddings
from app.services.feedback_service import FeedbackService
from app.services.rag_service import RAGService


class DummyVectorStore:
    def __init__(self):
        self.chunks: list[DocumentChunk] = []

    def add_chunks(self, chunks):
        self.chunks.extend(list(chunks))

    def search(self, query: str, top_k: int):
        _ = query
        selected = self.chunks[:top_k]
        return [
            RetrievedChunk(chunk_id=chunk.chunk_id, content=chunk.content, metadata=chunk.metadata, score=1.0 - index * 0.1)
            for index, chunk in enumerate(selected)
        ]

    def count_chunks(self):
        return len(self.chunks)


class DummyChatModel:
    def invoke(self, messages):
        question = messages[-1].content if messages else ""
        return SimpleNamespace(content=f"Mock answer for: {question.splitlines()[0] if question else 'unknown'}")


@dataclass(slots=True)
class TestContext:
    settings: Settings
    vector_store: DummyVectorStore
    chat_model: DummyChatModel
    container: AppContainer
    app: object
    client: TestClient


@pytest.fixture()
def test_context(tmp_path: Path) -> TestContext:
    settings = Settings(
        DATA_DIR=tmp_path / "data",
        UPLOAD_DIR=tmp_path / "data" / "uploads",
        FEEDBACK_DIR=tmp_path / "data" / "feedback",
        CHROMA_PERSIST_DIR=tmp_path / "data" / "chroma",
        GROQ_API_KEY="test-key",
    )
    settings.ensure_directories()

    vector_store = DummyVectorStore()
    chat_model = DummyChatModel()
    embeddings = HashingEmbeddings()
    document_service = DocumentService(settings=settings)
    feedback_service = FeedbackService(settings=settings)
    dashboard_service = DashboardService(settings=settings, vector_store=vector_store)
    rag_service = RAGService(vector_store=vector_store, chat_model=chat_model, default_top_k=settings.default_top_k)

    container = AppContainer(
        settings=settings,
        embeddings=embeddings,
        chat_model=chat_model,
        vector_store=vector_store,
        document_service=document_service,
        rag_service=rag_service,
        feedback_service=feedback_service,
        dashboard_service=dashboard_service,
    )

    app = create_app(container)
    with TestClient(app) as client:
        yield TestContext(settings=settings, vector_store=vector_store, chat_model=chat_model, container=container, app=app, client=client)
