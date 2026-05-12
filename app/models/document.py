from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class DocumentChunk:
    chunk_id: str
    content: str
    metadata: dict[str, Any]


@dataclass(slots=True)
class IngestedDocument:
    document_id: str
    filename: str
    mime_type: str | None
    source_path: Path
    chunks: list[DocumentChunk] = field(default_factory=list)


@dataclass(slots=True)
class RetrievedChunk:
    chunk_id: str
    content: str
    metadata: dict[str, Any]
    score: float | None = None


@dataclass(slots=True)
class FeedbackRecord:
    feedback_id: str
    question: str
    answer: str
    rating: int
    comment: str | None
    created_at: str
    sources: list[dict[str, Any]] = field(default_factory=list)
    conversation_id: str | None = None
