from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.core.container import AppContainer
from app.core.dependencies import get_container
from app.core.errors import EmptyDocumentError, IngestionError, UnsupportedDocumentError
from app.models.schemas import UploadResponse

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...), container: AppContainer = Depends(get_container)) -> UploadResponse:
    data = await file.read()
    try:
        document = container.document_service.ingest_upload(
            filename=file.filename or "uploaded-document",
            content_type=file.content_type,
            data=data,
        )
        container.vector_store.add_chunks(document.chunks)
    except UnsupportedDocumentError as exc:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc)) from exc
    except EmptyDocumentError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except IngestionError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return UploadResponse(
        document_id=document.document_id,
        filename=document.filename,
        chunks_indexed=len(document.chunks),
        message="Document uploaded and indexed successfully",
    )
