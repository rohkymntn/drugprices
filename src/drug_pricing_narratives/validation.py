from __future__ import annotations

from typing import Dict

def build_validation_sample(
    mention_rows: list,
    hearing_rows: list,
    n_segments: int = 400,
) -> list:
    if not mention_rows:
        return []
    hearing_ix = {h.get("hearing_id", ""): h for h in hearing_rows}
    by_narrative = {}
    for m in mention_rows:
        by_narrative.setdefault(m.get("narrative", ""), []).append(m)

    per_group = max(1, n_segments // max(1, len(by_narrative)))
    sample = []
    for _, group in by_narrative.items():
        sample.extend(group[:per_group])
    sample = sample[:n_segments]

    out = []
    for idx, row in enumerate(sample):
        text = str(hearing_ix.get(row.get("hearing_id", ""), {}).get("text", ""))[:800]
        out.append(
            {
                "segment_id": f"seg_{idx:05d}",
                "hearing_id": row.get("hearing_id", ""),
                "narrative_pred": row.get("narrative", ""),
                "stance_pred": row.get("stance", ""),
                "text_excerpt": text,
                "narrative_gold": "",
                "stance_gold": "",
            }
        )
    return out


def simple_precision_recall_f1(y_true: list, y_pred: list) -> Dict[str, float]:
    labels = sorted(set(y_true) | set(y_pred))
    rows = []
    for label in labels:
        tp = 0
        fp = 0
        fn = 0
        for truth, pred in zip(y_true, y_pred):
            if truth == label and pred == label:
                tp += 1
            elif truth != label and pred == label:
                fp += 1
            elif truth == label and pred != label:
                fn += 1
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        rows.append((precision, recall, f1))

    macro_precision = sum(r[0] for r in rows) / max(1, len(rows))
    macro_recall = sum(r[1] for r in rows) / max(1, len(rows))
    macro_f1 = sum(r[2] for r in rows) / max(1, len(rows))
    return {
        "macro_precision": macro_precision,
        "macro_recall": macro_recall,
        "macro_f1": macro_f1,
    }


def score_validation(gold_rows: list) -> Dict[str, Dict[str, float]]:
    clean = [
        row
        for row in gold_rows
        if row.get("narrative_gold") and row.get("stance_gold")
    ]
    if not clean:
        return {
            "narrative": {"macro_precision": 0.0, "macro_recall": 0.0, "macro_f1": 0.0},
            "stance": {"macro_precision": 0.0, "macro_recall": 0.0, "macro_f1": 0.0},
        }

    narrative_scores = simple_precision_recall_f1(
        [row.get("narrative_gold", "") for row in clean],
        [row.get("narrative_pred", "") for row in clean],
    )
    stance_scores = simple_precision_recall_f1(
        [row.get("stance_gold", "") for row in clean],
        [row.get("stance_pred", "") for row in clean],
    )
    return {"narrative": narrative_scores, "stance": stance_scores}
