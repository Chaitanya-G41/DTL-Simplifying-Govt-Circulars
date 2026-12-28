"""In-memory upload validation (file type, magic bytes, and size limits).

Uploads are never written to disk and filenames/contents are never logged.
"""

from dataclasses import dataclass
from pathlib import Path
from fastapi import HTTPException, Request, UploadFile
from python_multipart import MultipartParser
from python_multipart.exceptions import MultipartParseError
from python_multipart.multipart import parse_options_header

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_REQUEST_BYTES = MAX_UPLOAD_BYTES + 64 * 1024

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
    return validate_upload_bytes(
        await file.read(max_bytes + 1), file.filename or "", file.content_type or "", max_bytes
    )


def validate_upload_bytes(
    data: bytes, filename: str, content_type: str, max_bytes: int = MAX_UPLOAD_BYTES,
) -> ValidatedUpload:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file extension. Allowed: .pdf, .png, .jpg, .jpeg, .webp.",
        )

    content_type = content_type.lower().split(";")[0].strip()
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=415,
            detail="Unsupported content type. Upload a PDF or PNG/JPEG/WEBP image.",
        )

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


async def read_document_form(request: Request) -> tuple[ValidatedUpload, dict[str, str]]:
    """Parse a bounded multipart stream without UploadFile's disk spooling.

    No temporary-file factory is used. Limits apply even without Content-Length.
    Headers, fields, file count and the entire request are bounded as well.
    """
    content_type, options = parse_options_header(request.headers.get("content-type", ""))
    boundary = options.get(b"boundary", b"")
    if content_type != b"multipart/form-data" or not boundary or len(boundary) > 200:
        raise HTTPException(400, "Expected multipart/form-data with a valid boundary.")

    fields: dict[str, str] = {}
    upload: ValidatedUpload | None = None
    part: dict = {}
    part_count = 0
    complete = False

    def begin():
        nonlocal part_count
        part_count += 1
        if part_count > 4:
            raise HTTPException(400, "Too many form parts.")
        part.clear()
        part.update(headers={}, header_name=bytearray(), header_value=bytearray(),
                    header_bytes=0, data=bytearray())

    def header_data(key, data, start, end):
        part["header_bytes"] += end - start
        if part["header_bytes"] > 8192:
            raise HTTPException(400, "Form headers are too large.")
        part[key].extend(data[start:end])

    def header_end():
        part["headers"][bytes(part["header_name"]).lower()] = bytes(part["header_value"])
        part["header_name"].clear()
        part["header_value"].clear()

    def headers_finished():
        disposition, values = parse_options_header(part["headers"].get(b"content-disposition", b""))
        if disposition != b"form-data" or b"name" not in values:
            raise HTTPException(400, "Invalid form part.")
        name = values[b"name"].decode("utf-8", errors="replace")
        is_file = b"filename" in values
        if is_file:
            if name != "file" or upload is not None:
                raise HTTPException(400, "Upload exactly one file.")
        elif name not in {"language", "ocr_langs", "use_demo_cache"} or name in fields:
            raise HTTPException(400, "Unknown or duplicate form field.")
        part.update(name=name, is_file=is_file, filename=values.get(b"filename", b""))

    def data_received(data, start, end):
        limit = MAX_UPLOAD_BYTES if part["is_file"] else 4096
        if len(part["data"]) + end - start > limit:
            raise HTTPException(413, "File or form field exceeds its size limit.")
        part["data"].extend(data[start:end])

    def end():
        nonlocal upload
        if part["is_file"]:
            upload = validate_upload_bytes(
                bytes(part["data"]), part["filename"].decode("utf-8", errors="replace"),
                part["headers"].get(b"content-type", b"").decode("ascii", errors="replace"),
            )
        else:
            try:
                fields[part["name"]] = part["data"].decode("utf-8")
            except UnicodeDecodeError as exc:
                raise HTTPException(400, "Form fields must use UTF-8.") from exc
        part["data"].clear()

    def finished():
        nonlocal complete
        complete = True

    parser = MultipartParser(boundary, {
        "on_part_begin": begin,
        "on_header_field": lambda d, s, e: header_data("header_name", d, s, e),
        "on_header_value": lambda d, s, e: header_data("header_value", d, s, e),
        "on_header_end": header_end,
        "on_headers_finished": headers_finished,
        "on_part_data": data_received,
        "on_part_end": end,
        "on_end": finished,
    })
    total = 0
    try:
        async for chunk in request.stream():
            total += len(chunk)
            if total > MAX_REQUEST_BYTES:
                raise HTTPException(413, "Upload request exceeds the size limit.")
            parser.write(chunk)
        parser.finalize()
    except MultipartParseError as exc:
        raise HTTPException(400, "Malformed multipart upload.") from exc
    if not complete:
        raise HTTPException(400, "Incomplete multipart upload.")
    if upload is None:
        raise HTTPException(422, "Choose a PDF or photo first.")
    return upload, fields
