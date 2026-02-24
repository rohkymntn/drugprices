from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List


@dataclass
class MediaRecordSchema:
    doc_id: str
    source: str
    section: str
    publication_date: str
    author: str
    title: str
    text: str
    quote_speakers: List[str]
    outlet_type: str


def phase2_media_model() -> Dict:
    return {
        "sources": ["nyt", "wsj", "policy_outlets", "stakeholder_opeds"],
        "required_fields": list(asdict(MediaRecordSchema(
            doc_id="",
            source="",
            section="",
            publication_date="",
            author="",
            title="",
            text="",
            quote_speakers=[],
            outlet_type="",
        )).keys()),
        "metrics": [
            "lagged_narrative_correlation",
            "quote_source_share",
            "balanced_view_evidence_asymmetry",
        ],
        "join_keys": {
            "time_key": "year_month",
            "narrative_key": "narrative_unit",
        },
        "balanced_view_test": {
            "description": "Flag articles that frame opposing claims as equivalent despite asymmetry in cited evidence cues.",
            "inputs": ["article_level_narrative_mentions", "evidence_cue_counts", "source_quote_diversity"],
        },
    }
