from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple


NARRATIVE_CODEBOOK: Dict[str, Dict[str, List[str]]] = {
    "innovationFunding": {
        "seed": [
            "stifling innovation",
            "fund research and development",
            "innovation incentives",
            "pipeline of cures",
        ],
        "expanded": [
            "r and d investment",
            "drug discovery",
            "biopharma innovation",
            "future cures",
            "innovation ecosystem",
        ],
    },
    "patientHarm": {
        "seed": [
            "patients cannot afford",
            "rationing medicine",
            "out of pocket burden",
            "medication nonadherence",
        ],
        "expanded": [
            "financial toxicity",
            "access barriers",
            "catastrophic spending",
            "skip doses",
            "debt for medicine",
        ],
    },
    "internationalComparison": {
        "seed": [
            "prices in other countries",
            "international reference pricing",
            "global benchmark",
        ],
        "expanded": [
            "oecd pricing",
            "european price controls",
            "canada prices",
            "foreign comparators",
        ],
    },
    "publicInvestment": {
        "seed": [
            "taxpayer funded research",
            "nih funded",
            "publicly funded science",
        ],
        "expanded": [
            "federal grants",
            "public subsidy",
            "government funded research",
            "bayh-dole",
        ],
    },
    "middlemenOpacity": {
        "seed": [
            "pharmacy benefit managers",
            "rebate system",
            "opaque supply chain",
            "spread pricing",
        ],
        "expanded": [
            "middlemen",
            "pbm practices",
            "formulary placement",
            "gross-to-net bubble",
        ],
    },
    "marketFreedom": {
        "seed": [
            "free market",
            "government price setting",
            "market competition",
            "price controls",
        ],
        "expanded": [
            "regulatory overreach",
            "state intervention",
            "market-based solutions",
            "competition policy",
        ],
    },
}


STANCE_CUES = {
    "supportive": [
        "evidence shows",
        "we support",
        "necessary reform",
        "urgent action",
        "critical to patients",
    ],
    "critical": [
        "flawed proposal",
        "harmful policy",
        "unintended consequences",
        "we oppose",
        "would undermine",
    ],
}

EVIDENCE_CUES = [
    "cbo",
    "gao",
    "peer-reviewed",
    "data show",
    "study finds",
    "estimate",
    "analysis indicates",
]

DISMISSIVE_CUES = [
    "anecdotal",
    "speculative",
    "unclear evidence",
    "unproven",
    "not credible",
]


@dataclass
class NarrativeMention:
    hearing_id: str
    narrative: str
    phrase: str
    count: int
    stance: str
    evidence_cues: int
    dismissive_cues: int


def _compile_patterns(codebook: Dict[str, Dict[str, List[str]]]) -> Dict[str, List[re.Pattern]]:
    patterns: Dict[str, List[re.Pattern]] = {}
    for narrative, bundles in codebook.items():
        phrases = bundles["seed"] + bundles["expanded"]
        patterns[narrative] = [re.compile(rf"\b{re.escape(p)}\b", re.IGNORECASE) for p in phrases]
    return patterns


def _detect_stance(text: str) -> str:
    lower = text.lower()
    for cue in STANCE_CUES["supportive"]:
        if cue in lower:
            return "supportive"
    for cue in STANCE_CUES["critical"]:
        if cue in lower:
            return "critical"
    return "neutral"


def _cue_count(text: str, cue_list: Iterable[str]) -> int:
    lower = text.lower()
    return sum(lower.count(cue.lower()) for cue in cue_list)


def tag_narratives(hearing_id: str, text: str) -> List[NarrativeMention]:
    mentions: List[NarrativeMention] = []
    patterns = _compile_patterns(NARRATIVE_CODEBOOK)
    stance = _detect_stance(text)
    evidence_count = _cue_count(text, EVIDENCE_CUES)
    dismissive_count = _cue_count(text, DISMISSIVE_CUES)

    for narrative, pattern_list in patterns.items():
        total = 0
        phrase_counts: List[Tuple[str, int]] = []
        raw_phrases = NARRATIVE_CODEBOOK[narrative]["seed"] + NARRATIVE_CODEBOOK[narrative]["expanded"]
        for raw_phrase, pattern in zip(raw_phrases, pattern_list):
            c = len(pattern.findall(text))
            total += c
            if c:
                phrase_counts.append((raw_phrase, c))
        for phrase, c in phrase_counts:
            mentions.append(
                NarrativeMention(
                    hearing_id=hearing_id,
                    narrative=narrative,
                    phrase=phrase,
                    count=c,
                    stance=stance,
                    evidence_cues=evidence_count,
                    dismissive_cues=dismissive_count,
                )
            )
        if total and not phrase_counts:
            mentions.append(
                NarrativeMention(
                    hearing_id=hearing_id,
                    narrative=narrative,
                    phrase="__aggregate__",
                    count=total,
                    stance=stance,
                    evidence_cues=evidence_count,
                    dismissive_cues=dismissive_count,
                )
            )
    return mentions
