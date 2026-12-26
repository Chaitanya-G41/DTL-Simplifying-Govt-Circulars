"""Safe document errors; messages never include uploaded content."""


class InvalidDocumentError(ValueError):
    pass


class OCRUnavailableError(RuntimeError):
    pass
