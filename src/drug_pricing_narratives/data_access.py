from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Dict, Iterable, Iterator, List, Optional


DRUG_PRICING_KEYWORDS = [
    "drug price",
    "drug pricing",
    "prescription drug",
    "medicare negotiation",
    "pharmaceutical pricing",
    "insulin price",
    "pbm",
    "pharmacy benefit manager",
    "launch price",
    "affordability",
]


POTENTIAL_FIELD_MAP = {
    "hearing_id": ["hearing_id", "id", "hearingId", "uid"],
    "title": ["title", "hearing_title", "name"],
    "date": ["date", "hearing_date", "datetime", "created_at"],
    "committee": ["committee", "committee_name"],
    "chamber": ["chamber", "house_or_senate"],
    "speaker": ["speaker", "speaker_name", "witness_name", "name"],
    "speaker_affiliation": ["speaker_affiliation", "witness_affiliation", "affiliation", "organization"],
    "speaker_role": ["speaker_role", "witness_role", "role"],
    "text": ["text", "transcript", "content", "body"],
}


@dataclass
class HearingRecord:
    hearing_id: str
    title: str
    date: str
    year: int
    committee: str
    chamber: str
    speaker: str
    speaker_affiliation: str
    speaker_role: str
    text: str
    source: str


def _pick_field(record: Dict, candidates: List[str], default: str = "") -> str:
    for key in candidates:
        if key in record and record[key] is not None:
            return str(record[key]).strip()
    return default


def _year_from_date(date_text: str) -> int:
    if not date_text:
        return 0
    try:
        return datetime.fromisoformat(date_text.replace("Z", "+00:00")).year
    except ValueError:
        pass

    match = re.search(r"(19|20)\d{2}", date_text)
    return int(match.group(0)) if match else 0


def normalize_record(record: Dict, source: str = "cocohd") -> HearingRecord:
    normalized = {
        field: _pick_field(record, keys) for field, keys in POTENTIAL_FIELD_MAP.items()
    }
    date_text = normalized["date"]
    year = _year_from_date(date_text)

    hearing_id = normalized["hearing_id"] or f"row_{abs(hash(json.dumps(record, sort_keys=True))) % 10**10}"
    return HearingRecord(
        hearing_id=hearing_id,
        title=normalized["title"],
        date=date_text,
        year=year,
        committee=normalized["committee"],
        chamber=normalized["chamber"],
        speaker=normalized["speaker"],
        speaker_affiliation=normalized["speaker_affiliation"],
        speaker_role=normalized["speaker_role"],
        text=normalized["text"],
        source=source,
    )


def load_cocohd_records(
    sample_size: int = 0,
    split: str = "train",
    hf_token: Optional[str] = None,
) -> Iterator[HearingRecord]:
    token = hf_token or os.environ.get("HUGGINGFACE_HUB_TOKEN")
    from datasets import load_dataset  # imported lazily so local fallback still works

    ds = load_dataset(
        "gtfintechlab/CoCoHD_transcripts",
        split=split,
        streaming=True,
        token=token,
    )

    count = 0
    for row in ds:
        yield normalize_record(dict(row), source="cocohd")
        count += 1
        if sample_size and count >= sample_size:
            break


def load_local_jsonl(path: str) -> Iterator[HearingRecord]:
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            yield normalize_record(row, source="local_jsonl")


def inspect_schema(records: Iterable[HearingRecord], original_keys: Optional[List[str]] = None) -> Dict:
    count = 0
    missing = {k: 0 for k in POTENTIAL_FIELD_MAP}
    years: Dict[int, int] = {}

    for record in records:
        payload = asdict(record)
        count += 1
        for key, val in payload.items():
            if key in missing and not val:
                missing[key] += 1
        if record.year:
            years[record.year] = years.get(record.year, 0) + 1

    return {
        "record_count": count,
        "missing_normalized_fields": missing,
        "observed_years": sorted(years.keys()),
        "original_keys_sample": original_keys or [],
    }


def is_drug_pricing_hearing(text: str, title: str = "") -> bool:
    haystack = f"{title}\n{text}".lower()
    return any(keyword in haystack for keyword in DRUG_PRICING_KEYWORDS)


def filter_drug_pricing(records: Iterable[HearingRecord]) -> Iterator[HearingRecord]:
    for record in records:
        if is_drug_pricing_hearing(record.text, record.title):
            yield record


def to_rows(records: Iterable[HearingRecord]) -> List[Dict]:
    return [asdict(r) for r in records]
