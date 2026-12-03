"""Sentence splitter assigning S1, S2... with page numbers and positions."""

import re
from dataclasses import dataclass

from .pdf_extract import ExtractedBlock

# Abbreviations that should not trigger sentence splits on their trailing dot
ABBREVIATIONS = {
    "no",
    "nos",
    "rs",
    "dr",
    "mr",
    "mrs",
    "ms",
    "smt",
    "shri",
    "prof",
    "ref",
    "sl",
    "dt",
    "govt",
    "dept",
    "dist",
    "sec",
    "art",
    "st",
    "eg",
    "ie",
    "etc",
    "vs",
    "w.e.f",
}

SENTENCE_END_RE = re.compile(r"([.?!।॥]+)(?=\s+|$)")


@dataclass(frozen=True)
class SentenceItem:
    id: str
    page: int
    source: str
    text: str
    bbox: dict[str, float]


def _split_block_text(text: str) -> list[str]:
    """Split a block into sentences without breaking decimals, dates, or abbreviations."""
    normalized = " ".join(text.split())
    if not normalized:
        return []

    parts: list[str] = []
    start = 0
    for match in SENTENCE_END_RE.finditer(normalized):
        end_idx = match.end()
        punct = match.group(1)
        left_slice = normalized[start : match.start()]

        # Keep decimal/date numbers like 2.5 or 15.12.2026 together
        if punct == "." and end_idx < len(normalized) and normalized[end_idx : end_idx + 1].isdigit():
            continue

        # Keep short list numbering like "1." or "2." attached to its item
        stripped_left = left_slice.strip()
        if punct == "." and re.fullmatch(r"\d{1,2}", stripped_left):
            continue

        # Keep common abbreviations intact
        last_token = re.split(r"[\s(\[\"'/]+", stripped_left)[-1].lower().strip(".")
        if punct == "." and last_token in ABBREVIATIONS:
            continue

        segment = normalized[start:end_idx].strip()
        if segment:
            parts.append(segment)
        start = end_idx

    tail = normalized[start:].strip()
    if tail:
        parts.append(tail)

    return parts


def build_sentences(blocks: list[ExtractedBlock]) -> list[SentenceItem]:
    """Convert extracted page blocks into numbered sentences S1, S2, ..."""
    sentences: list[SentenceItem] = []
    counter = 1

    for block in blocks:
        for text in _split_block_text(block.text):
            sentences.append(
                SentenceItem(
                    id=f"S{counter}",
                    page=block.page,
                    source=block.source,
                    text=text,
                    bbox=block.bbox,
                )
            )
            counter += 1

    return sentences
