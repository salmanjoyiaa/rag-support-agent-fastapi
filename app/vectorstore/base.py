from typing import Protocol, Sequence

from app.models.document import DocumentChunk, RetrievedChunk


class VectorStore(Protocol):
    def add_chunks(self, chunks: Sequence[DocumentChunk]) -> None: ...

    def search(self, query: str, top_k: int) -> list[RetrievedChunk]: ...

    def count_chunks(self) -> int: ...
