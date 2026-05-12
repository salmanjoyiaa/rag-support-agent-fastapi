from app.core.errors import UnsupportedDocumentError
from app.services.document_service import DocumentService


def test_ingest_text_document_creates_chunks(test_context):
    service = DocumentService(test_context.settings)
    document = service.ingest_upload("policy.txt", "text/plain", b"Refunds are processed within 14 days. Additional terms apply.")

    assert document.document_id
    assert document.filename == "policy.txt"
    assert len(document.chunks) >= 1
    assert document.chunks[0].metadata["filename"] == "policy.txt"


def test_ingest_rejects_unknown_document_type(test_context):
    service = DocumentService(test_context.settings)
    try:
        service.ingest_upload("archive.zip", "application/zip", b"binary")
    except UnsupportedDocumentError:
        assert True
    else:
        raise AssertionError("Expected UnsupportedDocumentError")
