from fastapi import APIRouter, Depends, HTTPException, status

from app.core.container import AppContainer
from app.core.dependencies import get_container
from app.core.errors import LLMError, VectorStoreError
from app.models.schemas import ChatRequest, ChatResponse, SourceChunkResponse

router = APIRouter(prefix="/api/v1", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def ask_question(payload: ChatRequest, container: AppContainer = Depends(get_container)) -> ChatResponse:
    try:
        result = container.rag_service.answer_question(question=payload.question, top_k=payload.top_k)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except (LLMError, VectorStoreError) as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    sources = [
        SourceChunkResponse(
            chunk_id=chunk.chunk_id,
            content=chunk.content,
            metadata=chunk.metadata,
            score=chunk.score,
        )
        for chunk in result.sources
    ]

    return ChatResponse(
        answer=result.answer,
        sources=sources,
        conversation_id=payload.conversation_id,
        model=container.settings.groq_chat_model,
    )
