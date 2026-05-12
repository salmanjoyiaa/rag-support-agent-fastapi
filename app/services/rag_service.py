from dataclasses import dataclass
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.errors import LLMError
from app.models.document import RetrievedChunk
from app.vectorstore.base import VectorStore


@dataclass(slots=True)
class AnswerResult:
    answer: str
    sources: list[RetrievedChunk]


class RAGService:
    def __init__(self, vector_store: VectorStore, chat_model: Any, default_top_k: int = 4):
        self._vector_store = vector_store
        self._chat_model = chat_model
        self._default_top_k = default_top_k

    def answer_question(self, question: str, top_k: int | None = None) -> AnswerResult:
        normalized_question = question.strip()
        if not normalized_question:
            raise ValueError("Question cannot be empty")

        limit = top_k or self._default_top_k
        sources = self._vector_store.search(normalized_question, limit)
        context = self._build_context(sources)

        messages = [
            SystemMessage(
                content=(
                    "You are a customer support assistant. Answer using only the provided context. "
                    "If the context does not contain the answer, say that you do not have enough information."
                )
            ),
            HumanMessage(
                content=(
                    f"Question:\n{normalized_question}\n\n"
                    f"Context:\n{context or 'No relevant document context was retrieved.'}"
                )
            ),
        ]

        try:
            response = self._chat_model.invoke(messages)
        except Exception as exc:  # pragma: no cover - external provider failure
            raise LLMError(str(exc)) from exc

        answer = self._normalize_response(response)
        return AnswerResult(answer=answer, sources=sources)

    def _build_context(self, sources: list[RetrievedChunk]) -> str:
        if not sources:
            return ""

        lines: list[str] = []
        for index, chunk in enumerate(sources, start=1):
            metadata = chunk.metadata
            source_bits = [
                f"source={metadata.get('filename', 'unknown')}",
                f"page={metadata.get('page_number', 'n/a')}",
                f"chunk={metadata.get('chunk_index', 'n/a')}",
                f"score={chunk.score:.3f}" if chunk.score is not None else "score=n/a",
            ]
            lines.append(f"[{index}] {' | '.join(source_bits)}\n{chunk.content}")
        return "\n\n".join(lines)

    @staticmethod
    def _normalize_response(response: Any) -> str:
        if hasattr(response, "content"):
            content = response.content
            if isinstance(content, str):
                return content.strip()
            return str(content).strip()
        if isinstance(response, str):
            return response.strip()
        return str(response).strip()
