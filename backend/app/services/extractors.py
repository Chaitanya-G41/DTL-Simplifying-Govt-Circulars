"""Regex extraction of dates and monetary amounts with sentence IDs and context."""

from dataclasses import dataclass
from datetime import date
import re

from .masking import normalize_indic_digits

MONTH_MAP = {
    "jan": 1,
    "january": 1,
    "जनवरी": 1,
    "ಜನವರಿ": 1,
    "ஜனவரி": 1,
    "జనవరి": 1,
    "feb": 2,
    "february": 2,
    "फरवरी": 2,
    "ಫೆಬ್ರವರಿ": 2,
    "பிப்ரவரி": 2,
    "ఫిబ్రవరి": 2,
    "mar": 3,
    "march": 3,
    "मार्च": 3,
    "ಮಾರ್ಚ್": 3,
    "மார்ச்": 3,
    "మార్చి": 3,
    "apr": 4,
    "april": 4,
    "अप्रैल": 4,
    "ಏಪ್ರಿಲ್": 4,
    "ஏப்ரல்": 4,
    "ఏప్రిల్": 4,
    "may": 5,
    "मई": 5,
    "ಮೇ": 5,
    "மே": 5,
    "మే": 5,
    "jun": 6,
    "june": 6,
    "जून": 6,
    "ಜೂನ್": 6,
    "ஜூன்": 6,
    "జూన్": 6,
    "jul": 7,
    "july": 7,
    "जुलाई": 7,
    "ಜುಲೈ": 7,
    "ஜூலை": 7,
    "జూలై": 7,
    "aug": 8,
    "august": 8,
    "अगस्त": 8,
    "ಆಗಸ್ಟ್": 8,
    "ஆகஸ்ட்": 8,
    "ఆగస్టు": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "सितंबर": 9,
    "ಸೆಪ್ಟೆಂಬರ್": 9,
    "செப்டம்பர்": 9,
    "సెప్టెంబర్": 9,
    "oct": 10,
    "october": 10,
    "अक्टूबर": 10,
    "ಅಕ್ಟೋಬರ್": 10,
    "அக்டோபர்": 10,
    "అక్టోబర్": 10,
    "nov": 11,
    "november": 11,
    "नवंबर": 11,
    "ನವೆಂಬರ್": 11,
    "நவம்பர்": 11,
    "నవంబర్": 11,
    "dec": 12,
    "december": 12,
    "दिसंबर": 12,
    "ಡಿಸೆಂಬರ್": 12,
    "డిసెంబర్": 12,
    "டிசம்பர்": 12,
}

MONTH_ALT = "|".join(sorted(MONTH_MAP.keys(), key=len, reverse=True))

# Date regexes run on digit-normalized text while slicing original sentence text
ISO_DATE_RE = re.compile(r"(?<!\d)(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)")
DMY_NUMERIC_RE = re.compile(r"(?<!\d)(\d{1,2})\s?[-/.](\d{1,2})\s?[-/.](\d{2,4})(?!\d)")
DMY_TEXT_RE = re.compile(
    rf"(?<!\d)(\d{{1,2}})(?:st|nd|rd|th)?[\s,-]+({MONTH_ALT})[\s,.-]+(\d{{4}})(?!\d)",
    re.IGNORECASE,
)
MDY_TEXT_RE = re.compile(
    rf"({MONTH_ALT})\s+(\d{{1,2}})(?:st|nd|rd|th)?[\s,]+(\d{{4}})(?!\d)",
    re.IGNORECASE,
)

DEADLINE_CUE_RE = re.compile(
    r"(?:"
    r"last\s+date|deadline|due\s+date|closing\s+date|on\s+or\s+before|"
    r"submit(?:ted)?\s+by|apply\s+(?:before|by|till|until)|valid\s+(?:till|upto|up\s+to)|"
    r"ಕೊನೆಯ\s+ದಿನಾಂಕ|ಅಂತಿಮ\s+ದಿನಾಂಕ|ಒಳಗಾಗಿ|"
    r"अंतिम\s+तिथि|आखिरी\s+तारीख|तक\s+जमा|"
    r"கடைசி\s+தேதி|இறுதி\s+நாள்|"
    r"చివరి\s+తేదీ|గడువు"
    r")",
    re.IGNORECASE,
)

NON_DEADLINE_CUE_RE = re.compile(
    r"\b(?:issued\s+on|dated|published\s+on|circular\s+date|w\.e\.f\.?)\b",
    re.IGNORECASE,
)

SCALE_WORDS = (
    r"lakhs?|lacs?|crores?|"
    r"ಲಕ್ಷ|ಕೋಟಿ|"
    r"लाख|करोड़|"
    r"லட்சம்|கோடி|"
    r"లక్షలు|లక్ష|కోట్లు|కోటి"
)

CURRENCY_PREFIXES = r"(?:₹|(?<!\w)(?:Rs\.?|INR|ರೂ\.?|रु\.?|ரூ\.?|రూ\.?))"
CURRENCY_SUFFIXES = r"(?:rupees|rs\.?|inr|ರೂಪಾಯಿ|रुपये|ரூபாய்|రూపాయలు)"

AMOUNT_PREFIX_RE = re.compile(
    rf"({CURRENCY_PREFIXES})\s*(\d[\d,]*(?:\.\d{{1,2}})?)(?:\s+({SCALE_WORDS}))?(?:\s*/-)?",
    re.IGNORECASE,
)
AMOUNT_SCALE_RE = re.compile(
    rf"(?<!\d)(\d[\d,]*(?:\.\d{{1,2}})?)\s+({SCALE_WORDS})(?:\s+{CURRENCY_SUFFIXES})?(?:\s*/-)?",
    re.IGNORECASE,
)
AMOUNT_SUFFIX_RE = re.compile(
    rf"(?<!\d)(\d[\d,]*(?:\.\d{{1,2}})?)\s*(?:({SCALE_WORDS})\s+)?({CURRENCY_SUFFIXES})(?:\s*/-)?",
    re.IGNORECASE,
)
AMOUNT_SLASH_DASH_RE = re.compile(r"(?<!\d)(\d[\d,]*(?:\.\d{1,2})?)/-")


@dataclass(frozen=True)
class DateMatch:
    raw: str
    normalized: str
    sentence_id: str
    page: int
    has_deadline_cue: bool
    context: str


@dataclass(frozen=True)
class AmountMatch:
    raw: str
    normalized: str
    sentence_id: str
    page: int
    context: str


def _valid_dmy(day: int, month: int, year: int) -> str | None:
    if year < 100:
        year += 2000
    if not (1900 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31):
        return None
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _build_context(masked_sentences: list[dict], index: int) -> str:
    parts: list[str] = []
    if index > 0:
        parts.append(masked_sentences[index - 1]["masked_text"])
    parts.append(masked_sentences[index]["masked_text"])
    if index + 1 < len(masked_sentences):
        parts.append(masked_sentences[index + 1]["masked_text"])
    joined = " | ".join(parts)
    return joined[:280]


def extract_dates(sentences: list[dict]) -> list[DateMatch]:
    """Extract dates keeping original text, normalized ISO date, sentence ID, and context."""
    matches: list[DateMatch] = []

    for idx, sent in enumerate(sentences):
        raw_text = sent["text"]
        norm_text = normalize_indic_digits(raw_text)
        context = _build_context(sentences, idx)
        curr_masked = sent["masked_text"]
        prev_masked = sentences[idx - 1]["masked_text"] if idx > 0 else ""
        next_masked = sentences[idx + 1]["masked_text"] if idx + 1 < len(sentences) else ""
        has_cue = bool(DEADLINE_CUE_RE.search(curr_masked)) or (
            not bool(NON_DEADLINE_CUE_RE.search(curr_masked))
            and (
                bool(DEADLINE_CUE_RE.search(prev_masked))
                or bool(DEADLINE_CUE_RE.search(next_masked))
            )
        )

        found_spans: list[tuple[int, int, str]] = []

        for m in ISO_DATE_RE.finditer(norm_text):
            iso = _valid_dmy(int(m.group(3)), int(m.group(2)), int(m.group(1)))
            if iso:
                found_spans.append((m.start(), m.end(), iso))

        for m in DMY_NUMERIC_RE.finditer(norm_text):
            iso = _valid_dmy(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if iso:
                found_spans.append((m.start(), m.end(), iso))

        for m in DMY_TEXT_RE.finditer(norm_text):
            month_num = MONTH_MAP.get(m.group(2).lower())
            if month_num:
                iso = _valid_dmy(int(m.group(1)), month_num, int(m.group(3)))
                if iso:
                    found_spans.append((m.start(), m.end(), iso))

        for m in MDY_TEXT_RE.finditer(norm_text):
            month_num = MONTH_MAP.get(m.group(1).lower())
            if month_num:
                iso = _valid_dmy(int(m.group(2)), month_num, int(m.group(3)))
                if iso:
                    found_spans.append((m.start(), m.end(), iso))

        # Deduplicate overlapping spans within the same sentence
        found_spans.sort(key=lambda item: (item[0], -(item[1] - item[0])))
        last_end = -1
        for start, end, iso in found_spans:
            if start >= last_end:
                matches.append(
                    DateMatch(
                        raw=raw_text[start:end],
                        normalized=iso,
                        sentence_id=sent["id"],
                        page=sent["page"],
                        has_deadline_cue=has_cue,
                        context=context,
                    )
                )
                last_end = end

    return matches


def _normalize_amount_value(num_str: str, scale: str | None) -> str:
    clean_num = num_str.replace(",", "")
    try:
        val = float(clean_num)
    except ValueError:
        return clean_num
    scale_l = (scale or "").lower()
    if any(k in scale_l for k in ("lakh", "lac", "ಲಕ್ಷ", "लाख", "லட்சம்", "లక్ష")):
        val *= 100_000
    elif any(k in scale_l for k in ("crore", "ಕೋಟಿ", "करोड़", "கோடி", "కోటి", "కోట్లు")):
        val *= 10_000_000
    if val.is_integer():
        return f"INR {int(val)}"
    return f"INR {val:.2f}"


def extract_amounts(sentences: list[dict]) -> list[AmountMatch]:
    """Extract monetary amounts keeping original text, sentence ID, and nearby context."""
    matches: list[AmountMatch] = []

    for idx, sent in enumerate(sentences):
        raw_text = sent["text"]
        norm_text = normalize_indic_digits(raw_text)
        context = _build_context(sentences, idx)

        found_spans: list[tuple[int, int, str]] = []

        for m in AMOUNT_PREFIX_RE.finditer(norm_text):
            norm_val = _normalize_amount_value(m.group(2), m.group(3))
            found_spans.append((m.start(), m.end(), norm_val))

        for m in AMOUNT_SCALE_RE.finditer(norm_text):
            norm_val = _normalize_amount_value(m.group(1), m.group(2))
            found_spans.append((m.start(), m.end(), norm_val))

        for m in AMOUNT_SUFFIX_RE.finditer(norm_text):
            norm_val = _normalize_amount_value(m.group(1), m.group(2))
            found_spans.append((m.start(), m.end(), norm_val))

        for m in AMOUNT_SLASH_DASH_RE.finditer(norm_text):
            norm_val = _normalize_amount_value(m.group(1), None)
            found_spans.append((m.start(), m.end(), norm_val))

        found_spans.sort(key=lambda item: (item[0], -(item[1] - item[0])))
        last_end = -1
        for start, end, norm_val in found_spans:
            if start >= last_end:
                matches.append(
                    AmountMatch(
                        raw=raw_text[start:end],
                        normalized=norm_val,
                        sentence_id=sent["id"],
                        page=sent["page"],
                        context=context,
                    )
                )
                last_end = end

    return matches
