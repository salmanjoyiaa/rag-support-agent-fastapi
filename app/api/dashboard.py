from fastapi import APIRouter, Depends

from app.core.container import AppContainer
from app.core.dependencies import get_container
from app.models.schemas import (
    DashboardAnalyticsResponse,
    DashboardDocumentResponse,
    DashboardRatingBucketResponse,
    DashboardResponse,
    DashboardSourceUsageResponse,
    DashboardStatsResponse,
    DashboardTrendPointResponse,
)

router = APIRouter(prefix="/api/v1", tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(container: AppContainer = Depends(get_container)) -> DashboardResponse:
    data = container.dashboard_service.get_dashboard_data()
    return DashboardResponse(
        stats=DashboardStatsResponse(
            document_count=data.stats.document_count,
            chunk_count=data.stats.chunk_count,
            feedback_count=data.stats.feedback_count,
            average_rating=data.stats.average_rating,
        ),
        documents=[
            DashboardDocumentResponse(
                document_id=document.document_id,
                filename=document.filename,
                uploaded_at=document.uploaded_at,
                size_bytes=document.size_bytes,
            )
            for document in data.documents
        ],
        analytics=DashboardAnalyticsResponse(
            rating_distribution=[
                DashboardRatingBucketResponse(rating=bucket.rating, count=bucket.count)
                for bucket in data.analytics.rating_distribution
            ],
            feedback_timeline=[
                DashboardTrendPointResponse(date=point.date, count=point.count)
                for point in data.analytics.feedback_timeline
            ],
            source_usage=[
                DashboardSourceUsageResponse(filename=usage.filename, count=usage.count)
                for usage in data.analytics.source_usage
            ],
        ),
    )