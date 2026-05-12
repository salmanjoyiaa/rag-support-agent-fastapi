from __future__ import annotations

from typing import Sequence

import chromadb
from chromadb.api.models.Collection import Collection
from langchain_core.embeddings import Embeddings

from app.core.config import Settings
from app.models.document import DocumentChunk, RetrievedChunk


class ChromaVectorStore:
    def __init__(self, settings: Settings, embeddings: Embeddings):
        self._settings = settings
        self._embeddings = embeddings
        self._client = chromadb.PersistentClient(path=str(settings.chroma_persist_dir))
        self._collection: Collection = self._client.get_or_create_collection(
            name=settings.chroma_collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks: Sequence[DocumentChunk]) -> None:
        if not chunks:
            return

        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.content for chunk in chunks]
        metadatas = [self._sanitize_metadata(chunk.metadata) for chunk in chunks]
        embeddings = self._embeddings.embed_documents(documents)
        self._collection.upsert(ids=ids, documents=documents, metadatas=metadatas, embeddings=embeddings)

    def search(self, query: str, top_k: int) -> list[RetrievedChunk]:
        if not query.strip():
            return []

        query_embedding = self._embeddings.embed_query(query)
        result = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        documents = (result.get("documents") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        ids = (result.get("ids") or [[]])[0]

        retrieved: list[RetrievedChunk] = []
        for chunk_id, document, metadata, distance in zip(ids, documents, metadatas, distances, strict=False):
            score = None if distance is None else max(0.0, 1.0 - float(distance))
            retrieved.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    content=document,
                    metadata=dict(metadata or {}),
                    score=score,
                )
            )

        return retrieved

    def count_chunks(self) -> int:
        return self._collection.count()

    @staticmethod
    def _sanitize_metadata(metadata: dict[str, object]) -> dict[str, object]:
        sanitized: dict[str, object] = {}
        for key, value in metadata.items():
            if value is None or isinstance(value, (str, int, float, bool)):
                sanitized[key] = value
            else:
                sanitized[key] = str(value)
        return sanitized
