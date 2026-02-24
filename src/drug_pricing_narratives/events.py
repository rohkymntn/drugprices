from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import List, Optional


@dataclass(frozen=True)
class ReformWindow:
    event_id: str
    label: str
    start_date: date
    end_date: date


REFORM_WINDOWS: List[ReformWindow] = [
    ReformWindow(
        event_id="part_d_implementation",
        label="Medicare Part D implementation era",
        start_date=date(2003, 1, 1),
        end_date=date(2008, 12, 31),
    ),
    ReformWindow(
        event_id="aca_era",
        label="Affordable Care Act era",
        start_date=date(2009, 1, 1),
        end_date=date(2014, 12, 31),
    ),
    ReformWindow(
        event_id="drug_pricing_bills_2019_2021",
        label="Drug-pricing reform proposals 2019-2021",
        start_date=date(2019, 1, 1),
        end_date=date(2021, 12, 31),
    ),
    ReformWindow(
        event_id="ira_negotiation_era",
        label="Inflation Reduction Act negotiation era",
        start_date=date(2022, 1, 1),
        end_date=date(2026, 12, 31),
    ),
]


def parse_date_or_none(date_text: str) -> Optional[date]:
    if not date_text:
        return None
    try:
        return datetime.fromisoformat(date_text.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def event_for_date(date_text: str) -> str:
    parsed = parse_date_or_none(date_text)
    if not parsed:
        return "no_event_window"

    for event in REFORM_WINDOWS:
        if event.start_date <= parsed <= event.end_date:
            return event.event_id
    return "outside_defined_windows"
