from __future__ import annotations

from dataclasses import asdict
from math import sqrt
from typing import Dict, Iterable, List

from .codebook import NarrativeMention


def mentions_to_rows(mentions: Iterable[NarrativeMention]) -> List[Dict]:
    return [asdict(m) for m in mentions]


def add_text_length(hearing_rows: List[Dict]) -> List[Dict]:
    out = []
    for row in hearing_rows:
        cloned = dict(row)
        cloned["word_count"] = max(len(str(cloned.get("text", "")).split()), 1)
        out.append(cloned)
    return out


def normalized_prevalence(mention_rows: List[Dict], hearing_rows: List[Dict]) -> List[Dict]:
    if not mention_rows:
        return []
    hearing_ix = {r["hearing_id"]: r for r in hearing_rows}
    agg: Dict[tuple, Dict[str, float]] = {}
    for m in mention_rows:
        h = hearing_ix.get(m["hearing_id"], {})
        key = (h.get("year", 0), m.get("narrative", ""))
        slot = agg.setdefault(key, {"total_mentions": 0.0, "total_words": 0.0})
        slot["total_mentions"] += float(m.get("count", 0))
        slot["total_words"] += float(h.get("word_count", 1))
    out = []
    for (year, narrative), vals in sorted(agg.items()):
        total_words = vals["total_words"] or 1.0
        out.append(
            {
                "year": year,
                "narrative": narrative,
                "total_mentions": vals["total_mentions"],
                "total_words": total_words,
                "mentions_per_10k": vals["total_mentions"] / total_words * 10000.0,
            }
        )
    return out


def speaker_stratified_prevalence(mention_rows: List[Dict], hearing_rows: List[Dict]) -> List[Dict]:
    if not mention_rows:
        return []
    hearing_ix = {r["hearing_id"]: r for r in hearing_rows}
    agg: Dict[tuple, Dict[str, float]] = {}
    for m in mention_rows:
        h = hearing_ix.get(m["hearing_id"], {})
        key = (h.get("year", 0), h.get("speaker_role", ""), m.get("narrative", ""))
        slot = agg.setdefault(key, {"total_mentions": 0.0, "total_words": 0.0})
        slot["total_mentions"] += float(m.get("count", 0))
        slot["total_words"] += float(h.get("word_count", 1))
    out = []
    for (year, speaker_role, narrative), vals in sorted(agg.items()):
        total_words = vals["total_words"] or 1.0
        out.append(
            {
                "year": year,
                "speaker_role": speaker_role,
                "narrative": narrative,
                "total_mentions": vals["total_mentions"],
                "total_words": total_words,
                "mentions_per_10k": vals["total_mentions"] / total_words * 10000.0,
            }
        )
    return out


def legitimacy_map(mention_rows: List[Dict]) -> List[Dict]:
    if not mention_rows:
        return []
    agg: Dict[tuple, Dict[str, float]] = {}
    for m in mention_rows:
        key = (m.get("narrative", ""), m.get("stance", "neutral"))
        slot = agg.setdefault(key, {"total_mentions": 0.0, "evidence_cues": 0.0, "dismissive_cues": 0.0})
        slot["total_mentions"] += float(m.get("count", 0))
        slot["evidence_cues"] += float(m.get("evidence_cues", 0))
        slot["dismissive_cues"] += float(m.get("dismissive_cues", 0))
    out = []
    for (narrative, stance), vals in sorted(agg.items()):
        out.append(
            {
                "narrative": narrative,
                "stance": stance,
                "total_mentions": vals["total_mentions"],
                "evidence_cues": vals["evidence_cues"],
                "dismissive_cues": vals["dismissive_cues"],
                "legitimacy_delta": vals["evidence_cues"] - vals["dismissive_cues"],
            }
        )
    return out


def absence_map(mention_rows: List[Dict], hearing_rows: List[Dict]) -> List[Dict]:
    if not mention_rows:
        return []
    hearings_by_committee: Dict[str, set] = {}
    hearing_ix = {}
    for h in hearing_rows:
        committee = h.get("committee", "")
        hid = h.get("hearing_id", "")
        hearing_ix[hid] = h
        hearings_by_committee.setdefault(committee, set()).add(hid)

    observed_mentions: Dict[tuple, float] = {}
    for m in mention_rows:
        hid = m.get("hearing_id", "")
        committee = hearing_ix.get(hid, {}).get("committee", "")
        key = (committee, m.get("narrative", ""))
        observed_mentions[key] = observed_mentions.get(key, 0.0) + float(m.get("count", 0))

    observed_rows: List[Dict] = []
    for (committee, narrative), mentions in observed_mentions.items():
        n_hearings = max(1, len(hearings_by_committee.get(committee, set())))
        observed_rows.append(
            {
                "committee": committee,
                "narrative": narrative,
                "mentions": mentions,
                "n_hearings": float(n_hearings),
                "observed_rate": mentions / n_hearings,
            }
        )

    expected_by_narrative: Dict[str, Dict[str, float]] = {}
    for row in observed_rows:
        narrative = row["narrative"]
        slot = expected_by_narrative.setdefault(narrative, {"global_mentions": 0.0, "global_hearings": 0.0})
        slot["global_mentions"] += row["mentions"]
        slot["global_hearings"] += row["n_hearings"]

    out = []
    for row in observed_rows:
        exp = expected_by_narrative[row["narrative"]]
        expected_rate = exp["global_mentions"] / max(1.0, exp["global_hearings"])
        row_out = dict(row)
        row_out["expected_rate"] = expected_rate
        row_out["underrepresentation"] = expected_rate - row["observed_rate"]
        out.append(row_out)

    return sorted(out, key=lambda r: r["underrepresentation"], reverse=True)


def trend_bursts(yearly_rows: List[Dict]) -> List[Dict]:
    if not yearly_rows:
        return []
    by_narrative: Dict[str, List[Dict]] = {}
    for row in yearly_rows:
        by_narrative.setdefault(row["narrative"], []).append(row)

    out = []
    for narrative, rows in by_narrative.items():
        rows = sorted(rows, key=lambda r: r.get("year", 0))
        vals = [float(r.get("mentions_per_10k", 0.0)) for r in rows]
        mu = sum(vals) / len(vals)
        var = sum((x - mu) ** 2 for x in vals) / len(vals)
        sigma = sqrt(var)
        for row in rows:
            val = float(row.get("mentions_per_10k", 0.0))
            burst = (val - mu) / sigma if sigma > 0 else 0.0
            row_out = dict(row)
            row_out["burst_z"] = burst
            out.append(row_out)
    return sorted(out, key=lambda r: (r.get("narrative", ""), r.get("year", 0)))
