"""In-memory upload validation (file type, magic bytes, and size limits).

Uploads are never written to disk and filenames/contents are never logged.
"""

from dataclasses import dataclass
from pathlib import Path
from fastapi import HTTPException, UploadFile

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
    "application/octet-stream",  # some browsers/clients omit exact MIME; verified by magic bytes
}


@dataclass(frozen=True)
class ValidatedUpload:
    kind: str  # "pdf" or "image"
    extension: str
    content: bytes


def _detect_magic_kind(data: bytes) -> str | None:
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image"
    if data.startswith(b"\xff\xd8\xff"):
        return "image"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image"
    return None


async def read_and_validate_upload(
    file: UploadFile,
    max_bytes: int = MAX_UPLOAD_BYTES,
) -> ValidatedUpload:
    """Read an uploaded PDF or image into memory and validate type and size."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file extension. Allowed: .pdf, .png, .jpg, .jpeg, .webp.",
        )

    content_type = (file.content_type or "").lower().split(";")[0].strip()
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=415,
            detail="Unsupported content type. Upload a PDF or PNG/JPEG/WEBP image.",
        )

    data = await file.read(max_bytes + 1)
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
        )

    magic_kind = _detect_magic_kind(data)
    if magic_kind is None:
        raise HTTPException(
            status_code=400,
            detail="File content does not match a valid PDF or supported image.",
        )
    if ext == ".pdf" and magic_kind != "pdf":
        raise HTTPException(status_code=400, detail="File extension is .pdf but content is not a PDF.")
    if ext != ".pdf" and magic_kind != "image":
        raise HTTPException(status_code=400, detail="Image extension does not match PDF content.")

    return ValidatedUpload(kind=magic_kind, extension=ext, content=data)
