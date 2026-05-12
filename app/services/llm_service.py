from langchain_openai import ChatOpenAI

from app.core.config import Settings
from app.services.embeddings_service import HashingEmbeddings


def build_embeddings(settings: Settings) -> HashingEmbeddings:
    _ = settings
    return HashingEmbeddings()


def build_chat_model(settings: Settings) -> ChatOpenAI:
    if not settings.groq_api_key:
        raise ValueError("GROQ_API_KEY is required to start the chat model")

    return ChatOpenAI(
        model=settings.groq_chat_model,
        temperature=0,
        api_key=settings.groq_api_key,
        base_url=settings.groq_base_url,
    )
