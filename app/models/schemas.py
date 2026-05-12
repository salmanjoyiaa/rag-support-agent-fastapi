from typing import Any

from pydantic import BaseModel, Field


class SourceChunkResponse(BaseModel):
    chunk_id: str
    content: str
    metadata: dict[str, Any]
    score: float | None = None


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    chunks_indexed: int
    message: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=5000)
    conversation_id: str | None = None
    top_k: int | None = Field(default=None, ge=1, le=20)


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunkResponse]
    conversation_id: str | None = None
    model: str | None = None


class FeedbackRequest(BaseModel):
    question: str = Field(min_length=1, max_length=5000)
    answer: str = Field(min_length=1)
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=5000)
    conversation_id: str | None = None
    sources: list[SourceChunkResponse] = Field(default_factory=list)


class FeedbackResponse(BaseModel):
    feedback_id: str
    status: str
    created_at: str


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    vector_store: str


class DashboardDocumentResponse(BaseModel):
    document_id: str
    filename: str
    uploaded_at: str
    size_bytes: int


class DashboardStatsResponse(BaseModel):
    document_count: int
    chunk_count: int
    feedback_count: int
    average_rating: float | None = None


class DashboardRatingBucketResponse(BaseModel):
    rating: int
    count: int


class DashboardTrendPointResponse(BaseModel):
    date: str
    count: int


class DashboardSourceUsageResponse(BaseModel):
    filename: str
    count: int


class DashboardAnalyticsResponse(BaseModel):
    rating_distribution: list[DashboardRatingBucketResponse]
    feedback_timeline: list[DashboardTrendPointResponse]
    source_usage: list[DashboardSourceUsageResponse]


class DashboardResponse(BaseModel):
    stats: DashboardStatsResponse
    documents: list[DashboardDocumentResponse]
    analytics: DashboardAnalyticsResponse


class ErrorResponse(BaseModel):
    detail: str
    code: str | None = None
