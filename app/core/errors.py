class AppError(Exception):
    """Base application error."""


class UnsupportedDocumentError(AppError):
    pass


class EmptyDocumentError(AppError):
    pass


class IngestionError(AppError):
    pass


class VectorStoreError(AppError):
    pass


class LLMError(AppError):
    pass
