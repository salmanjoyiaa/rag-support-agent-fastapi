from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from app.core.config import Settings
from app.core.errors import VectorStoreError


@dataclass(slots=True)
class DashboardDocument:
    document_id: str
    filename: str
    uploaded_at: str
    size_bytes: int


@dataclass(slots=True)
class DashboardStats:
    document_count: int
    chunk_count: int
    feedback_count: int
    average_rating: float | None


@dataclass(slots=True)
class DashboardRatingBucket:
    rating: int
    count: int


@dataclass(slots=True)
class DashboardTrendPoint:
    date: str
    count: int


@dataclass(slots=True)
class DashboardSourceUsage:
    filename: str
    count: int


@dataclass(slots=True)
class DashboardAnalytics:
    rating_distribution: list[DashboardRatingBucket]
    feedback_timeline: list[DashboardTrendPoint]
    source_usage: list[DashboardSourceUsage]


@dataclass(slots=True)
class DashboardData:
    stats: DashboardStats
    documents: list[DashboardDocument]
    analytics: DashboardAnalytics


class DashboardService:
    def __init__(self, settings: Settings, vector_store):
        self._settings = settings
        self._vector_store = vector_store
        self._feedback_file = settings.feedback_dir / "feedback.jsonl"

    def get_dashboard_data(self) -> DashboardData:
        documents = self._list_documents()
        feedback_entries = self._read_feedback_entries()

        try:
            chunk_count = self._vector_store.count_chunks()
        except AttributeError as exc:  # pragma: no cover - fallback for non-Chroma test doubles
            raise VectorStoreError("Vector store does not expose count_chunks()") from exc

        return DashboardData(
            stats=DashboardStats(
                document_count=len(documents),
                chunk_count=chunk_count,
                feedback_count=len(feedback_entries),
                average_rating=self._calculate_average_rating(feedback_entries),
            ),
            documents=documents,
            analytics=self._build_analytics(feedback_entries),
        )

    def _list_documents(self) -> list[DashboardDocument]:
        if not self._settings.upload_dir.exists():
            return []

        documents: list[DashboardDocument] = []
        for folder in sorted(path for path in self._settings.upload_dir.iterdir() if path.is_dir()):
            files = sorted(file for file in folder.iterdir() if file.is_file())
            if not files:
                continue

            file_path = files[0]
            uploaded_at = datetime.fromtimestamp(file_path.stat().st_mtime, tz=timezone.utc).isoformat()
            documents.append(
                DashboardDocument(
                    document_id=folder.name,
                    filename=file_path.name,
                    uploaded_at=uploaded_at,
                    size_bytes=file_path.stat().st_size,
                )
            )

        return documents

    def _read_feedback_entries(self) -> list[dict]:
        if not self._feedback_file.exists():
            return []

        entries: list[dict] = []
        for raw_line in self._feedback_file.read_text(encoding="utf-8").splitlines():
            if not raw_line.strip():
                continue
            try:
                entries.append(json.loads(raw_line))
            except json.JSONDecodeError:
                continue
        return entries

    def _build_analytics(self, entries: list[dict[str, Any]]) -> DashboardAnalytics:
        rating_counter: Counter[int] = Counter()
        timeline_counter: Counter[str] = Counter()
        source_counter: Counter[str] = Counter()

        for entry in entries:
            rating = entry.get("rating")
            if isinstance(rating, (int, float)):
                rating_counter[int(rating)] += 1

            created_at = entry.get("created_at")
            if isinstance(created_at, str):
                day_key = self._safe_day_key(created_at)
                if day_key is not None:
                    timeline_counter[day_key] += 1

            for source in entry.get("sources", []):
                if not isinstance(source, dict):
                    continue
                filename = source.get("metadata", {}).get("filename")
                if isinstance(filename, str) and filename.strip():
                    source_counter[filename] += 1

        rating_distribution = [
            DashboardRatingBucket(rating=rating, count=rating_counter.get(rating, 0))
            for rating in range(1, 6)
        ]

        feedback_timeline = self._build_timeline_points(timeline_counter)
        source_usage = [
            DashboardSourceUsage(filename=filename, count=count)
            for filename, count in source_counter.most_common(5)
        ]

        return DashboardAnalytics(
            rating_distribution=rating_distribution,
            feedback_timeline=feedback_timeline,
            source_usage=source_usage,
        )

    def _build_timeline_points(self, timeline_counter: Counter[str]) -> list[DashboardTrendPoint]:
        today = datetime.now(timezone.utc).date()
        points: list[DashboardTrendPoint] = []
        for offset in range(6, -1, -1):
            day = today.fromordinal(today.toordinal() - offset)
            day_key = day.isoformat()
            points.append(DashboardTrendPoint(date=day_key, count=timeline_counter.get(day_key, 0)))
        return points

    @staticmethod
    def _safe_day_key(iso_timestamp: str) -> str | None:
        normalized = iso_timestamp.replace("Z", "+00:00")
        try:
            return datetime.fromisoformat(normalized).date().isoformat()
        except ValueError:
            return None

    @staticmethod
    def _calculate_average_rating(entries: list[dict]) -> float | None:
        ratings = [entry.get("rating") for entry in entries if isinstance(entry.get("rating"), (int, float))]
        if not ratings:
            return None
        return round(sum(float(rating) for rating in ratings) / len(ratings), 2)