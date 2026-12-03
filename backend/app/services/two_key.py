"""Two-Key Rule verification for dates and monetary amounts.

Cross-checks LLM-extracted deadline and money values against Phase 2 regex
extractions in the cited source sentences. Treats `has_deadline_cue` strictly
as a hint—never promotes an issue, old, or start date to a verified deadline.
"""

import re
from .card_schema import CircularCard
from .extractors import DEADLINE_CUE_RE, NON_DEADLINE_CUE_RE, extract_amounts, extract_dates
from .masking import normalize_indic_digits

# Extra non-deadline cues common in circulars (start/commencement/rescheduling/event)
START_OR_EVENT_CUE_RE = re.compile(
    r"\b(?:commencement\s+date|start\s+date|commences?\s+on|effective\s+from|"
    r"rescheduling|extended\s+from|superseded|earlier\s+circular)\b",
    re.IGNORECASE,
)


def _normalize_text_for_match(val: str) -> str:
    return re.sub(r"\s+", " ", normalize_indic_digits(val)).strip().lower()


def _date_matches_candidate(llm_val: str, cand_raw: str, cand_iso: str) -> bool:
    norm_llm = _normalize_text_for_match(llm_val)
    norm_raw = _normalize_text_for_match(cand_raw)
    if not norm_llm:
        return False
    if norm_llm == cand_iso.lower() or norm_llm == norm_raw:
        return True
    if cand_iso.lower() in norm_llm or norm_raw in norm_llm:
        return True
    # Also parse numeric date inside llm_val via extract_dates
    parsed = extract_dates([{"id": "TMP", "page": 1, "text": llm_val, "masked_text": llm_val}])
    return any(p.normalized == cand_iso for p in parsed)


def _amount_matches_candidate(llm_amount: str, llm_text: str, cand_raw: str, cand_norm: str) -> bool:
    combined = f"{llm_amount} {llm_text}".strip()
    norm_combined = _normalize_text_for_match(combined)
    norm_raw = _normalize_text_for_match(cand_raw)
    if norm_raw and norm_raw in norm_combined:
        return True

    parsed = extract_amounts([{"id": "TMP", "page": 1, "text": combined, "masked_text": combined}])
    if any(p.normalized == cand_norm for p in parsed):
        return True

    # Fallback: compare bare digits if LLM wrote plain "500" for "Rs. 500/-"
    cand_digits = re.sub(r"[^\d.]", "", cand_norm)
    llm_digits = re.sub(r"[^\d.]", "", normalize_indic_digits(llm_amount))
    return bool(cand_digits and llm_digits and cand_digits == llm_digits)


def apply_two_key_rule(
    card: CircularCard,
    regex_dates: list[dict],
    regex_amounts: list[dict],
    sentence_lookup: dict[str, dict],
) -> tuple[CircularCard, list[str]]:
    """Verify card deadline and money fields against regex extractions.

    Returns (updated_card, audit_notes). Never leaves an unverified value
    marked "verified".
    """
    notes: list[str] = []
    updated = card.model_copy(deep=True)

    # 1. Two-Key check on deadline
    dl_val = updated.deadline.value.strip()
    if dl_val:
        cited_ids = set(updated.deadline.source_ids)
        matching_regex = [
            d
            for d in regex_dates
            if d["sentence_id"] in cited_ids
            and _date_matches_candidate(dl_val, d["raw"], d["normalized"])
        ]

        if not matching_regex:
            updated.deadline.status = "check"
            notes.append(
                "Deadline could not be matched to a regex date in its cited source sentence; flagged for verification."
            )
        else:
            # Verify the cited sentence(s) actually express a deadline rather than only an issue/start date
            cited_texts = " ".join(
                sentence_lookup[sid]["text"]
                for sid in updated.deadline.source_ids
                if sid in sentence_lookup
            )
            has_explicit_deadline_words = bool(DEADLINE_CUE_RE.search(cited_texts))
            looks_like_non_deadline = (
                bool(NON_DEADLINE_CUE_RE.search(cited_texts))
                or bool(START_OR_EVENT_CUE_RE.search(cited_texts))
            ) and not has_explicit_deadline_words

            # Check if the specific date sits right after "commencement date ... i.e. <date>" or "from <date> to"
            raw_dl = matching_regex[0]["raw"]
            escaped = re.escape(raw_dl)
            is_old_or_start_span = bool(
                re.search(
                    rf"(?:extended\s+from|from|dated|commencement\s+date[^.\n]{{0,80}}|start\s+date[^.\n]{{0,80}})\s*{escaped}",
                    cited_texts,
                    re.IGNORECASE,
                )
            )

            # Also check if cited sentence contains multiple distinct dates without clear disambiguation
            distinct_dates_in_cited = {
                d["normalized"] for d in regex_dates if d["sentence_id"] in cited_ids
            }
            if looks_like_non_deadline or is_old_or_start_span:
                updated.deadline.status = "check"
                notes.append(
                    "Deadline candidate sits next to issue/old/commencement wording; flagged for verification."
                )
            elif not has_explicit_deadline_words and not any(d.get("has_deadline_cue") for d in matching_regex):
                updated.deadline.status = "check"
                notes.append(
                    "Cited sentence lacks clear deadline wording; flagged for verification."
                )
            elif len(distinct_dates_in_cited) > 1 and not has_explicit_deadline_words:
                updated.deadline.status = "check"
                notes.append(
                    "Multiple dates in cited sentence without explicit deadline wording; flagged for verification."
                )
            else:
                updated.deadline.status = "verified"

    # 2. Two-Key check on money items
    for idx, item in enumerate(updated.money):
        cited_ids = set(item.source_ids)
        if not item.amount.strip() and not item.text.strip():
            continue
        matched = [
            a
            for a in regex_amounts
            if a["sentence_id"] in cited_ids
            and _amount_matches_candidate(item.amount, item.text, a["raw"], a["normalized"])
        ]
        if matched:
            item.status = "verified"
        else:
            item.status = "check"
            notes.append(
                f"money[{idx}] amount could not be confirmed by regex in cited sentences; flagged for verification."
            )

    return updated, notes
