"""Conservative verification of critical values against their cited sentences."""

from decimal import Decimal, InvalidOperation
import re

from .card_schema import CircularCard
from .extractors import DEADLINE_CUE_RE, NON_DEADLINE_CUE_RE, extract_amounts, extract_dates
from .masking import normalize_indic_digits

NON_DEADLINE_RE = re.compile(
    rf"{NON_DEADLINE_CUE_RE.pattern}|"
    r"\b(?:commencement\s+date|start\s+date|commences?\s+on|effective\s+from|"
    r"programme\s+starts?|interview|examination|event|superseded|earlier\s+circular)\b",
    re.IGNORECASE,
)


def _parsed_dates(text: str):
    return extract_dates([{"id": "TMP", "page": 1, "text": text, "masked_text": text}])


def _parsed_amounts(text: str):
    return extract_amounts([{"id": "TMP", "page": 1, "text": text, "masked_text": text}])


def _date_matches_candidate(value: str, candidate: dict) -> bool:
    # A value mentioning both an unsupported and a supported date must not pass.
    dates = _parsed_dates(value)
    return bool(len(dates) == 1 and dates[0].raw == value.strip()
                and dates[0].normalized == candidate["normalized"])


def _amount_matches_candidate(value: str, candidate: dict) -> bool:
    amounts = _parsed_amounts(value)
    if amounts:
        return bool(len(amounts) == 1 and amounts[0].raw == value.strip()
                    and amounts[0].normalized == candidate["normalized"])
    # Only a wholly numeric value may use the bare-number fallback.
    number = normalize_indic_digits(value).strip().replace(",", "")
    if not re.fullmatch(r"\d+(?:\.\d{1,2})?", number):
        return False
    try:
        return Decimal(number) == Decimal(candidate["normalized"].removeprefix("INR "))
    except InvalidOperation:
        return False


def _has_deadline_context(candidate: dict, lookup: dict[str, dict]) -> bool:
    sentence = lookup.get(candidate["sentence_id"], {})
    text = normalize_indic_digits(sentence.get("text", ""))
    raw = normalize_indic_digits(candidate["raw"])
    # Repeated occurrences are ambiguous: do not guess which one was cited.
    if text.count(raw) != 1:
        return False
    start = text.index(raw)
    before, after = text[:start], text[start + len(raw):]
    if re.search(r"\b(?:from|dated|issued\s+on)\s*[:,-]?\s*$", before, re.I):
        return False

    deadlines = list(DEADLINE_CUE_RE.finditer(before))
    other_dates = list(NON_DEADLINE_RE.finditer(before))
    if deadlines:
        cue = deadlines[-1]
        # An issue-date heading governs the entire comma-separated list until
        # a later deadline cue, not just the first date after "dated".
        if other_dates and other_dates[-1].start() > cue.start():
            return False
        intervening = before[cue.end():]
        earlier_dates = _parsed_dates(intervening)
        if earlier_dates:
            # Explicit extension "from X to Y" is the one unambiguous range.
            return bool(
                len(earlier_dates) == 1
                and re.search(r"\bextended\s+from\b", intervening, re.I)
                and re.search(r"\bto\s*$", intervening, re.I)
            )
        return True

    if not other_dates and len(_parsed_dates(text)) == 1 and DEADLINE_CUE_RE.search(after):
        return True

    # A standalone date under a deadline heading is supported. Arbitrary dates
    # beside a deadline sentence (e.g. an interview date) are not.
    if (before + after).strip(" \t\r\n.:;,-()"):
        return False
    ordered = list(lookup)
    if candidate["sentence_id"] not in ordered:
        return False
    index = ordered.index(candidate["sentence_id"])
    if index == 0:
        return False
    previous = lookup[ordered[index - 1]]
    heading = previous.get("text", "")
    return bool(
        previous.get("page") == sentence.get("page")
        and heading.rstrip().endswith(":")
        and DEADLINE_CUE_RE.search(heading)
        and not NON_DEADLINE_RE.search(heading)
        and not _parsed_dates(heading)
    )


def apply_two_key_rule(
    card: CircularCard,
    regex_dates: list[dict],
    regex_amounts: list[dict],
    sentence_lookup: dict[str, dict],
) -> tuple[CircularCard, list[str]]:
    updated = card.model_copy(deep=True)
    notes: list[str] = []
    updated.deadline.normalized_date = ""  # Never trust a model-supplied ISO value.
    if updated.deadline.value.strip():
        matches = [
            d for d in regex_dates
            if d["sentence_id"] in updated.deadline.source_ids
            and _date_matches_candidate(updated.deadline.value, d)
            and _has_deadline_context(d, sentence_lookup)
        ]
        if matches and updated.deadline.status != "check":
            updated.deadline.status = "verified"
            updated.deadline.normalized_date = matches[0]["normalized"]
        else:
            updated.deadline.status = "check"
            notes.append("Deadline lacks unambiguous support in its source; verify with the office.")

    for index, item in enumerate(updated.money):
        candidates = [a for a in regex_amounts if a["sentence_id"] in item.source_ids]
        # The displayed amount must pass independently of the description.
        amount_ok = bool(item.amount.strip()) and any(
            _amount_matches_candidate(item.amount, candidate) for candidate in candidates
        )
        supported = {a["normalized"] for a in candidates}
        description_ok = all(a.normalized in supported for a in _parsed_amounts(item.text))
        if amount_ok and description_ok and item.status != "check":
            item.status = "verified"
        else:
            item.status = "check"
            notes.append(f"money[{index}] could not be confirmed independently; verify with the office.")
    return updated, notes
