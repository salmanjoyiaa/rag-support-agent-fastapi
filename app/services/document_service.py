import io
from pathlib import Path
from typing import Iterable
from uuid import uuid4

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.core.config import Settings
from app.core.errors import EmptyDocumentError, IngestionError, UnsupportedDocumentError
from app.models.document import DocumentChunk, IngestedDocument


class DocumentService:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", " ", ""],
        )

    def ingest_upload(self, filename: str, content_type: str | None, data: bytes) -> IngestedDocument:
        if not filename:
            raise UnsupportedDocumentError("Missing filename")
        if not data:
            raise EmptyDocumentError("Uploaded file was empty")

        document_id = uuid4().hex
        source_path = self._persist_original(document_id=document_id, filename=filename, data=data)
        pages = self._extract_pages(filename=filename, content_type=content_type, data=data)
        chunks = self._chunk_pages(
            document_id=document_id,
            filename=filename,
            source_path=source_path,
            pages=pages,
            content_type=content_type,
        )

        if not chunks:
            raise EmptyDocumentError("No textual content could be extracted from the uploaded document")

        return IngestedDocument(
            document_id=document_id,
            filename=filename,
            mime_type=content_type,
            source_path=source_path,
            chunks=chunks,
        )

    def _persist_original(self, document_id: str, filename: str, data: bytes) -> Path:
        document_dir = self._settings.upload_dir / document_id
        document_dir.mkdir(parents=True, exist_ok=True)
        source_path = document_dir / filename
        source_path.write_bytes(data)
        return source_path

    def _extract_pages(self, filename: str, content_type: str | None, data: bytes) -> list[tuple[int | None, str]]:
        suffix = Path(filename).suffix.lower()
        is_pdf = suffix == ".pdf" or (content_type or "").lower() == "application/pdf"
        is_text = suffix in {".txt", ".md", ".markdown"} or (content_type or "").lower().startswith("text/")

        if is_pdf:
            try:
                reader = PdfReader(io.BytesIO(data))
            except Exception as exc:  # pragma: no cover - error mapping handled by caller
                raise IngestionError(f"Failed to read PDF document: {exc}") from exc

            pages: list[tuple[int | None, str]] = []
            for page_number, page in enumerate(reader.pages, start=1):
                page_text = (page.extract_text() or "").strip()
                if page_text:
                    pages.append((page_number, page_text))
            return pages

        if is_text:
            try:
                text = data.decode("utf-8", errors="replace").strip()
            except Exception as exc:  # pragma: no cover - defensive
                raise IngestionError(f"Failed to decode text document: {exc}") from exc
            return [(None, text)] if text else []

        raise UnsupportedDocumentError("Only PDF and plain text documents are supported")

    def _chunk_pages(
        self,
        document_id: str,
        filename: str,
        source_path: Path,
        pages: Iterable[tuple[int | None, str]],
        content_type: str | None,
    ) -> list[DocumentChunk]:
        source_type = "pdf" if (content_type or "").lower() == "application/pdf" or Path(filename).suffix.lower() == ".pdf" else "text"
        chunks: list[DocumentChunk] = []

        for page_number, page_text in pages:
            for chunk_index, chunk_text in enumerate(self._splitter.split_text(page_text)):
                if not chunk_text.strip():
                    continue
                chunk_id = f"{document_id}-{page_number or 'text'}-{chunk_index}"
                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        content=chunk_text.strip(),
                        metadata={
                            "document_id": document_id,
                            "filename": filename,
                            "source_path": str(source_path),
                            "content_type": content_type or "text/plain",
                            "source_type": source_type,
                            "page_number": page_number,
                            "chunk_index": chunk_index,
                            "char_count": len(chunk_text.strip()),
                        },
                    )
                )

        return chunks
