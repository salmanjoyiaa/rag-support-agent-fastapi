from fastapi import APIRouter, Depends, status

from app.core.container import AppContainer
from app.core.dependencies import get_container
from app.models.schemas import FeedbackRequest, FeedbackResponse

router = APIRouter(prefix="/api/v1", tags=["feedback"])


@router.post("/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def submit_feedback(payload: FeedbackRequest, container: AppContainer = Depends(get_container)) -> FeedbackResponse:
    record = container.feedback_service.record_feedback(payload)
    return FeedbackResponse(feedback_id=record.feedback_id, status="recorded", created_at=record.created_at)
