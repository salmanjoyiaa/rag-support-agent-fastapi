import json
from dataclasses import asdict
from datetime import datetime, timezone
from uuid import uuid4

from app.core.config import Settings
from app.models.document import FeedbackRecord
from app.models.schemas import FeedbackRequest


class FeedbackService:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._feedback_file = settings.feedback_dir / "feedback.jsonl"
        self._feedback_file.parent.mkdir(parents=True, exist_ok=True)

    def record_feedback(self, payload: FeedbackRequest) -> FeedbackRecord:
        record = FeedbackRecord(
            feedback_id=uuid4().hex,
            question=payload.question,
            answer=payload.answer,
            rating=payload.rating,
            comment=payload.comment,
            created_at=datetime.now(timezone.utc).isoformat(),
            sources=[source.model_dump() for source in payload.sources],
            conversation_id=payload.conversation_id,
        )
        self._append_record(record)
        return record

    def _append_record(self, record: FeedbackRecord) -> None:
        with self._feedback_file.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")

    def count_feedback(self) -> int:
        if not self._feedback_file.exists():
            return 0

        return sum(1 for line in self._feedback_file.read_text(encoding="utf-8").splitlines() if line.strip())
