"""In-memory PII masking for Aadhaar, phone, PAN, and account numbers.

Supports ASCII and Indic digits (Kannada, Devanagari/Hindi, Tamil, Telugu).
Mask mappings are kept in memory only for the active request and never written
to disk or logged.
"""

from dataclasses import dataclass
import re

# 1-to-1 Indic digit -> ASCII digit mapping (length-preserving)
INDIC_TO_ASCII_DIGITS = str.maketrans(
    "೦೧೨೩೪೫೬೭೮೯"  # Kannada
    "०१२३४५६७८९"  # Devanagari / Hindi
    "௦௧௨௩௪௫௬௭௮௯"  # Tamil
    "౦౧౨౩౪౫౬౭౮౯",  # Telugu
    "0123456789" * 4,
)

# Guard keywords indicating an official circular/reference number (do not mask)
CIRCULAR_REF_CONTEXT_RE = re.compile(
    r"(?:"
    r"(?:circular|memo|notification|order|g\.?o\.?|ref(?:erence)?|file|f\.?|letter|proc(?:eedings)?|reg\.?|sl\.?)\s*(?:no\.?|number)?|"
    r"\bno\.|"
    r"vide|"
    r"ಸುತ್ತೋಲೆ(?:\s*ಸಂಖ್ಯೆ)?|ಪತ್ರ\s*ಸಂಖ್ಯೆ|ಸಂಖ್ಯೆ|"
    r"परिपत्र(?:\s*संख्या)?|पत्र\s*संख्या|संख्या|क्रमांक|"
    r"சுற்றறிக்கை(?:\s*எண்)?|எண்|"
    r"సర్క్యులర్(?:\s*సంఖ్య)?|సంఖ్య"
    r")[\s:.\-/]{0,12}$",
    re.IGNORECASE,
)

CURRENCY_PREFIX_RE = re.compile(
    r"(?:₹|(?<!\w)(?:rs\.?|inr|ರೂ\.?|रु\.?|ரூ\.?|రూ\.?))\s*$",
    re.IGNORECASE,
)

ACCOUNT_HINT_RE = re.compile(
    r"(?:a/c|acct|account|bank\s*no|sb\s*no|ifsc|ಖಾತೆ|खाता|கணக்கு|ఖాతా)",
    re.IGNORECASE,
)

PHONE_HINT_RE = re.compile(
    r"(?:mob(?:ile)?|phone|ph|cell|tel(?:ephone)?|contact|helpline|whatsapp|"
    r"ಮೊಬೈಲ್|ದೂರವಾಣಿ|मोबाइल|फोन|दूरभाष|மொபைல்|தொலைபேசி|మొబైల్|ఫోన్)",
    re.IGNORECASE,
)

AADHAAR_HINT_RE = re.compile(
    r"(?:aadhaar|aadhar|uid|uidai|ಆಧಾರ್|आधार|ஆதார்|ఆధార్)",
    re.IGNORECASE,
)

# Patterns applied on digit-normalized text (same character indices as original)
# Lookarounds allow trailing sentence punctuation (e.g. "9876543210.") while
# blocking longer numbers, fractions (.50), comma-grouped amounts (,000), or paths (/2026).
PAN_RE = re.compile(r"(?<![A-Za-z0-9/])[A-Z]{5}\d{4}[A-Z](?![A-Za-z0-9/])")
AADHAAR_GROUPED_RE = re.compile(
    r"(?<![\d/\\-])(?<!\d[.,])\d{4}[\s-]\d{4}[\s-]\d{4}(?![\d/])(?![.,-]\d)"
)
AADHAAR_COMPACT_RE = re.compile(
    r"(?<![\d/\\-])(?<!\d[.,])\d{12}(?![\d/])(?![.,-]\d)"
)
PHONE_RE = re.compile(
    r"(?<![\d/\\-])(?<!\d[.,])(?:\+91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?![\d/])(?![.,-]\d)"
)
ACCOUNT_RE = re.compile(
    r"(?<![\d/\\-])(?<!\d[.,])\d{9,18}(?![\d/])(?![.,-]\d)"
)


@dataclass
class MaskingResult:
    masked_text: str
    mask_map: dict[str, str]
    counts: dict[str, int]


def normalize_indic_digits(text: str) -> str:
    """Convert Kannada, Devanagari, Tamil, and Telugu digits to ASCII 0-9."""
    return text.translate(INDIC_TO_ASCII_DIGITS)


def _is_protected_context(norm_text: str, start: int, end: int, kind: str) -> bool:
    before = norm_text[max(0, start - 32) : start]
    after = norm_text[end : min(len(norm_text), end + 16)]

    # Never mask currency amounts (e.g. Rs. 100000000 or ₹ 100000000/-)
    if CURRENCY_PREFIX_RE.search(before):
        return True
    if re.match(r"^\s*(?:/-|lakh|lakhs|lac|crore|crores|rupees|inr)\b", after, re.I):
        return True

    # Never mask parts of slash/hyphen-joined circular reference codes (e.g. CIR/2026/123456789)
    if start > 0 and norm_text[start - 1] in "/\\":
        return True
    if end < len(norm_text) and norm_text[end] in "/\\":
        return True

    if kind == "account":
        # Protect reference/circular numbers unless explicit account context is present
        has_account_hint = bool(ACCOUNT_HINT_RE.search(before))
        if CIRCULAR_REF_CONTEXT_RE.search(before) and not has_account_hint:
            return True

    if kind == "phone":
        # Protect reference/circular numbers unless explicit phone/mobile context is present
        has_phone_hint = bool(PHONE_HINT_RE.search(before))
        if CIRCULAR_REF_CONTEXT_RE.search(before) and not has_phone_hint:
            return True

    if kind == "aadhaar_compact":
        # Treat 12 digits as Aadhaar when Aadhaar hint is nearby, or valid UIDAI start [2-9]
        # and not preceded by circular ref or account hint
        if ACCOUNT_HINT_RE.search(before) and not AADHAAR_HINT_RE.search(before):
            return True
        if CIRCULAR_REF_CONTEXT_RE.search(before) and not AADHAAR_HINT_RE.search(before):
            return True

    return False


def mask_sensitive_text(
    text: str,
    existing_map: dict[str, str] | None = None,
    counters: dict[str, int] | None = None,
) -> MaskingResult:
    """Mask PAN, Aadhaar, phone, and account numbers in memory."""
    norm = normalize_indic_digits(text)
    mask_map = dict(existing_map) if existing_map else {}
    counts = (
        dict(counters)
        if counters
        else {"aadhaar": 0, "phone": 0, "pan": 0, "account": 0}
    )

    candidates: list[tuple[int, int, str]] = []

    for m in PAN_RE.finditer(norm):
        if not _is_protected_context(norm, m.start(), m.end(), "pan"):
            candidates.append((m.start(), m.end(), "pan"))

    for m in AADHAAR_GROUPED_RE.finditer(norm):
        if not _is_protected_context(norm, m.start(), m.end(), "aadhaar"):
            candidates.append((m.start(), m.end(), "aadhaar"))

    for m in AADHAAR_COMPACT_RE.finditer(norm):
        if not _is_protected_context(norm, m.start(), m.end(), "aadhaar_compact"):
            digits_only = re.sub(r"\D", "", m.group(0))
            before = norm[max(0, m.start() - 32) : m.start()]
            if AADHAAR_HINT_RE.search(before) or digits_only[0] in "23456789":
                candidates.append((m.start(), m.end(), "aadhaar"))

    for m in PHONE_RE.finditer(norm):
        if not _is_protected_context(norm, m.start(), m.end(), "phone"):
            candidates.append((m.start(), m.end(), "phone"))

    for m in ACCOUNT_RE.finditer(norm):
        if not _is_protected_context(norm, m.start(), m.end(), "account"):
            candidates.append((m.start(), m.end(), "account"))

    # Resolve overlaps deterministically: earlier start wins, then longer match, then priority
    priority = {"pan": 0, "aadhaar": 1, "phone": 2, "account": 3}
    candidates.sort(key=lambda item: (item[0], -(item[1] - item[0]), priority[item[2]]))

    selected: list[tuple[int, int, str]] = []
    last_end = -1
    for start, end, kind in candidates:
        if start >= last_end:
            selected.append((start, end, kind))
            last_end = end

    # Build masked string using slices from the original text
    out_parts: list[str] = []
    cursor = 0
    for start, end, kind in selected:
        out_parts.append(text[cursor:start])
        counts[kind] += 1
        token = f"[{kind.upper()}_{counts[kind]}]"
        mask_map[token] = text[start:end]
        out_parts.append(token)
        cursor = end
    out_parts.append(text[cursor:])

    return MaskingResult(
        masked_text="".join(out_parts),
        mask_map=mask_map,
        counts=counts,
    )
