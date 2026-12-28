"""PDF text-layer extraction with PyMuPDF and per-page OCR fallback.

Detects missing text layers as well as garbled / non-Unicode legacy font
text layers (e.g., Nudi, Baraha, KrutiDev, Shree-Lipi, CID/PUA corruption)
and routes such pages to local OCR instead.
"""

from dataclasses import dataclass
import re
import numpy as np
import pymupdf

from .ocr import OCRResult, run_local_ocr_on_bgr
from .errors import InvalidDocumentError, OCRUnavailableError

MIN_TEXT_LAYER_CHARS = 15

LEGACY_INDIC_FONT_RE = re.compile(
    r"(?:nudi|baraha|kruti|devlys|chanakya|shree|akruti|susha|walkman|anu|aps|bhasha)",
    re.IGNORECASE,
)

# Indic Unicode blocks: Devanagari, Bengali..Malayalam (covers hi, kn, ta, te)
INDIC_UNICODE_RE = re.compile(r"[\u0900-\u0D7F]")

# Latin-1 Supplement / Latin Extended letters typical of legacy 8-bit Indic font encodings
GARBLED_EXT_LATIN_RE = re.compile(r"[\u00C0-\u024F]")
WEIRD_INLINE_SYMBOL_RE = re.compile(r"[~^`\\|{}\[\]£§©®±µ¼½¾¿]")


@dataclass(frozen=True)
class ExtractedBlock:
    page: int
    source: str  # "pdf_text" or "ocr"
    text: str
    bbox: dict[str, float]  # normalized [0..1]


@dataclass(frozen=True)
class PDFExtractionResult:
    blocks: list[ExtractedBlock]
    page_sources: dict[int, str]
    ocr_warnings: list[str]
    ocr_langs_used: list[str]
    missing_ocr_langs: list[str]


def is_text_layer_garbled(
    raw_text: str,
    font_names: list[str] | None = None,
) -> tuple[bool, str | None]:
    """Return (True, reason) when extracted PDF text appears corrupted or non-Unicode."""
    non_ws = [ch for ch in raw_text if not ch.isspace()]
    if not non_ws:
        return True, "empty text layer"

    total = len(non_ws)
    has_unicode_indic = bool(INDIC_UNICODE_RE.search(raw_text))

    # 1. Replacement chars (U+FFFD) or Private Use Area glyphs (U+E000..U+F8FF)
    corrupt_chars = sum(
        1 for ch in non_ws if ch == "\ufffd" or ("\uE000" <= ch <= "\uF8FF")
    )
    if corrupt_chars >= 3 or (corrupt_chars / total) >= 0.02:
        return True, "replacement/PUA characters detected"

    # 2. Known legacy non-Unicode Indic font names when text lacks Unicode Indic script
    if font_names and not has_unicode_indic:
        for fname in font_names:
            if LEGACY_INDIC_FONT_RE.search(fname or ""):
                return True, f"legacy non-Unicode font detected ({fname})"

    # 3. High density of Latin-1 extended chars or weird symbols inside tokens
    if not has_unicode_indic:
        ext_latin_count = len(GARBLED_EXT_LATIN_RE.findall(raw_text))
        weird_sym_count = len(WEIRD_INLINE_SYMBOL_RE.findall(raw_text))
        if (ext_latin_count + weird_sym_count) / total >= 0.05:
            return True, "garbled non-Unicode glyph mapping detected"

        tokens = raw_text.split()
        if len(tokens) >= 4:
            suspicious_tokens = sum(
                1
                for tok in tokens
                if re.search(r"[A-Za-z][;~^`|{}\[\]\\@][A-Za-z]", tok)
                or GARBLED_EXT_LATIN_RE.search(tok)
            )
            if suspicious_tokens / len(tokens) >= 0.2:
                return True, "high rate of corrupted word tokens"

    # 4. General unprintable/unexpected symbol ratio check
    normal_chars = sum(
        1
        for ch in non_ws
        if ch.isalnum()
        or ("\u0900" <= ch <= "\u0D7F")
        or ch in ".,:;!?/-()[]\"'%₹+&–—"
    )
    if normal_chars / total < 0.65:
        return True, "low readable character ratio"

    return False, None


def extract_pdf_blocks(
    pdf_bytes: bytes,
    requested_ocr_langs: list[str] | None = None,
) -> PDFExtractionResult:
    try:
        return _extract_pdf_blocks(pdf_bytes, requested_ocr_langs)
    except OCRUnavailableError:
        raise
    except (pymupdf.FileDataError, ValueError, RuntimeError) as exc:
        raise InvalidDocumentError("Could not read this PDF. Upload an intact, unlocked PDF.") from exc


def _extract_pdf_blocks(
    pdf_bytes: bytes,
    requested_ocr_langs: list[str] | None = None,
) -> PDFExtractionResult:
    """Extract text blocks per page with PyMuPDF; OCR missing or garbled pages."""
    blocks: list[ExtractedBlock] = []
    page_sources: dict[int, str] = {}
    ocr_warnings: list[str] = []
    ocr_langs_used: set[str] = set()
    missing_ocr_langs: set[str] = set()

    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        if doc.needs_pass:
            raise InvalidDocumentError("Password-protected PDFs cannot be processed.")
        for page_index, page in enumerate(doc, start=1):
            raw_text = (page.get_text("text") or "").strip()
            non_space_chars = sum(1 for ch in raw_text if not ch.isspace())
            font_names = [f[3] for f in page.get_fonts() if len(f) > 3]
            garbled, garbled_reason = (
                is_text_layer_garbled(raw_text, font_names=font_names)
                if non_space_chars >= MIN_TEXT_LAYER_CHARS
                else (False, None)
            )

            if non_space_chars >= MIN_TEXT_LAYER_CHARS and not garbled:
                page_sources[page_index] = "pdf_text"
                width = max(float(page.rect.width), 1.0)
                height = max(float(page.rect.height), 1.0)

                # get_text("blocks"): (x0, y0, x1, y1, text, block_no, block_type)
                for block in page.get_text("blocks"):
                    x0, y0, x1, y1, text, _, block_type = block
                    if block_type != 0:  # skip non-text image blocks
                        continue
                    cleaned = " ".join((text or "").split())
                    if not cleaned:
                        continue
                    blocks.append(
                        ExtractedBlock(
                            page=page_index,
                            source="pdf_text",
                            text=cleaned,
                            bbox={
                                "x0": round(max(0.0, x0 / width), 4),
                                "y0": round(max(0.0, y0 / height), 4),
                                "x1": round(min(1.0, x1 / width), 4),
                                "y1": round(min(1.0, y1 / height), 4),
                            },
                        )
                    )
            else:
                page_sources[page_index] = "ocr"
                if garbled and garbled_reason:
                    ocr_warnings.append(
                        f"Page {page_index}: garbled text layer ({garbled_reason}); routed to local OCR."
                    )
                pix = page.get_pixmap(dpi=300, alpha=False)
                img_rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
                    pix.height, pix.width, pix.n
                )
                img_bgr = img_rgb[:, :, ::-1].copy()
                ocr_res: OCRResult = run_local_ocr_on_bgr(
                    img_bgr, requested_langs=requested_ocr_langs
                )
                ocr_langs_used.update(ocr_res.used_langs)
                missing_ocr_langs.update(ocr_res.missing_target_langs)
                if ocr_res.low_quality_warning:
                    ocr_warnings.append(f"Page {page_index}: {ocr_res.low_quality_warning}")
                for line in ocr_res.lines:
                    blocks.append(
                        ExtractedBlock(
                            page=page_index,
                            source="ocr",
                            text=line.text,
                            bbox=line.bbox,
                        )
                    )

    return PDFExtractionResult(
        blocks=blocks,
        page_sources=page_sources,
        ocr_warnings=ocr_warnings,
        ocr_langs_used=sorted(ocr_langs_used),
        missing_ocr_langs=sorted(missing_ocr_langs),
    )
