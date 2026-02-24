from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Dict, List

from .codebook import tag_narratives
from .data_access import filter_drug_pricing, inspect_schema, load_cocohd_records, load_local_jsonl, to_rows
from .events import event_for_date
from .metrics import (
    absence_map,
    add_text_length,
    legitimacy_map,
    mentions_to_rows,
    normalized_prevalence,
    speaker_stratified_prevalence,
    trend_bursts,
)
from .phase2_media import phase2_media_model
from .validation import build_validation_sample, score_validation


def _ensure_dirs() -> None:
    Path("outputs").mkdir(parents=True, exist_ok=True)
    Path("data/local").mkdir(parents=True, exist_ok=True)
    Path("data/validation").mkdir(parents=True, exist_ok=True)


def _load_records(sample_size: int) -> List:
    try:
        return list(load_cocohd_records(sample_size=sample_size))
    except Exception:
        local_path = Path("data/local/cocohd_transcripts.jsonl")
        if not local_path.exists():
            raise
        return list(load_local_jsonl(str(local_path)))


def _write_csv(path: str, rows: List[Dict]) -> None:
    if not rows:
        Path(path).write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _read_csv(path: str) -> List[Dict]:
    csv_path = Path(path)
    if not csv_path.exists() or csv_path.read_text(encoding="utf-8").strip() == "":
        return []
    with open(path, "r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run_schema_inspection(sample_size: int = 100) -> Dict:
    _ensure_dirs()
    records = _load_records(sample_size=sample_size)
    report = inspect_schema(records)
    Path("outputs/schema_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def run_hearings_baseline(sample_size: int = 0) -> Dict:
    _ensure_dirs()
    records = _load_records(sample_size=sample_size)
    filtered = list(filter_drug_pricing(records))
    hearing_rows = to_rows(filtered)
    if not hearing_rows:
        for p in [
            "outputs/hearing_subset.csv",
            "outputs/narrative_mentions.csv",
            "outputs/yearly_narrative_trends.csv",
            "outputs/speaker_narrative_trends.csv",
            "outputs/legitimacy_map.csv",
            "outputs/absence_map.csv",
            "outputs/burst_scores.csv",
        ]:
            Path(p).write_text("", encoding="utf-8")
        return {"hearing_count": 0, "mention_count": 0}

    for row in hearing_rows:
        row["event_window"] = event_for_date(str(row.get("date", "")))
    hearing_rows = add_text_length(hearing_rows)
    _write_csv("outputs/hearing_subset.csv", hearing_rows)

    mentions = []
    for row in hearing_rows:
        m = tag_narratives(hearing_id=str(row.get("hearing_id", "")), text=str(row.get("text", "")))
        mentions.extend(m)
    mention_rows = mentions_to_rows(mentions)
    _write_csv("outputs/narrative_mentions.csv", mention_rows)

    yearly_rows = normalized_prevalence(mention_rows, hearing_rows)
    speaker_rows = speaker_stratified_prevalence(mention_rows, hearing_rows)
    legit_rows = legitimacy_map(mention_rows)
    absence_rows = absence_map(mention_rows, hearing_rows)
    burst_rows = trend_bursts(yearly_rows)

    _write_csv("outputs/yearly_narrative_trends.csv", yearly_rows)
    _write_csv("outputs/speaker_narrative_trends.csv", speaker_rows)
    _write_csv("outputs/legitimacy_map.csv", legit_rows)
    _write_csv("outputs/absence_map.csv", absence_rows)
    _write_csv("outputs/burst_scores.csv", burst_rows)

    return {"hearing_count": len(hearing_rows), "mention_count": len(mention_rows)}


def prepare_validation_sample(n_segments: int = 400) -> Dict:
    _ensure_dirs()
    hearing_rows = _read_csv("outputs/hearing_subset.csv")
    mention_rows = _read_csv("outputs/narrative_mentions.csv")
    sample_rows = build_validation_sample(mention_rows=mention_rows, hearing_rows=hearing_rows, n_segments=n_segments)
    _write_csv("outputs/validation_sample.csv", sample_rows)
    rubric = {
        "instructions": [
            "Read each excerpt and assign narrative_gold and stance_gold.",
            "Use narrative labels from the codebook; leave blank only if no label applies.",
            "Use stance_gold in {supportive, critical, neutral}.",
        ],
        "quality_controls": [
            "Double-code 10 percent of segments for reliability.",
            "Resolve disagreements before scoring automated labels.",
        ],
    }
    Path("outputs/validation_rubric.json").write_text(json.dumps(rubric, indent=2), encoding="utf-8")
    return {"sample_size": len(sample_rows)}


def run_validation_scoring(gold_file: str) -> Dict:
    _ensure_dirs()
    gold_rows = _read_csv(gold_file)
    metrics = score_validation(gold_rows)
    Path("outputs/validation_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def write_phase2_template() -> Dict:
    _ensure_dirs()
    model = phase2_media_model()
    Path("outputs/phase2_media_model.json").write_text(json.dumps(model, indent=2), encoding="utf-8")
    return model
