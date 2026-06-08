"""
agentika performance analytics — tracks per-content engagement metrics.

Append-only CSV at ~/.hermes/clients/{client_id}/analytics/performance.csv
"""

from __future__ import annotations

import csv
import json
import os
import time
from dataclasses import dataclass, field, asdict
from datetime import date
from pathlib import Path
from typing import Any


ANALYTICS_DIR = Path(os.environ.get("AGENTIKA_LEDGER_DIR", "~/.hermes/clients")).expanduser()


@dataclass
class PerformanceRecord:
    client_id: str
    content_id: str
    platform: str
    impressions: int = 0
    clicks: int = 0
    reactions: int = 0
    comments: int = 0
    saves: int = 0
    shares: int = 0
    leads: int = 0
    measurement_window: str = "24h"   # "24h" | "48h" | "7d" | "30d"
    source: str = "manual"            # "manual" | "api" | "estimated"
    recorded_at: str = field(default_factory=lambda: date.today().isoformat())
    timestamp: float = field(default_factory=time.time)

    @property
    def engagement_rate(self) -> float:
        if self.impressions == 0:
            return 0.0
        engaged = self.reactions + self.comments + self.saves + self.shares
        return round(engaged / self.impressions, 4)

    @property
    def click_through_rate(self) -> float:
        if self.impressions == 0:
            return 0.0
        return round(self.clicks / self.impressions, 4)


_FIELDS = [
    "client_id", "content_id", "platform",
    "impressions", "clicks", "reactions", "comments", "saves", "shares", "leads",
    "measurement_window", "source", "recorded_at", "timestamp",
]


def _path(client_id: str) -> Path:
    p = ANALYTICS_DIR / client_id / "analytics" / "performance.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def record(entry: PerformanceRecord) -> None:
    """Append a performance record to the client's CSV."""
    path = _path(entry.client_id)
    is_new = not path.exists()
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=_FIELDS)
        if is_new:
            writer.writeheader()
        row = {k: getattr(entry, k) for k in _FIELDS}
        writer.writerow(row)


def read(client_id: str) -> list[PerformanceRecord]:
    """Read all performance records for a client."""
    path = _path(client_id)
    if not path.exists():
        return []
    entries = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            entries.append(PerformanceRecord(
                client_id=row["client_id"],
                content_id=row["content_id"],
                platform=row["platform"],
                impressions=int(row.get("impressions", 0)),
                clicks=int(row.get("clicks", 0)),
                reactions=int(row.get("reactions", 0)),
                comments=int(row.get("comments", 0)),
                saves=int(row.get("saves", 0)),
                shares=int(row.get("shares", 0)),
                leads=int(row.get("leads", 0)),
                measurement_window=row.get("measurement_window", "24h"),
                source=row.get("source", "manual"),
                recorded_at=row.get("recorded_at", ""),
                timestamp=float(row.get("timestamp", 0)),
            ))
    return entries


def latest_per_content(client_id: str) -> dict[str, PerformanceRecord]:
    """Return the most recent record per content_id (by timestamp)."""
    all_records = read(client_id)
    latest: dict[str, PerformanceRecord] = {}
    for r in all_records:
        if r.content_id not in latest or r.timestamp > latest[r.content_id].timestamp:
            latest[r.content_id] = r
    return latest


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="agentika performance tracker")
    subs = parser.add_subparsers(dest="command")

    rec = subs.add_parser("record", help="Record a performance data point")
    rec.add_argument("--client-id", required=True)
    rec.add_argument("--content-id", required=True)
    rec.add_argument("--platform", required=True)
    rec.add_argument("--impressions", type=int, default=0)
    rec.add_argument("--clicks", type=int, default=0)
    rec.add_argument("--reactions", type=int, default=0)
    rec.add_argument("--comments", type=int, default=0)
    rec.add_argument("--saves", type=int, default=0)
    rec.add_argument("--shares", type=int, default=0)
    rec.add_argument("--leads", type=int, default=0)
    rec.add_argument("--window", default="24h")
    rec.add_argument("--source", default="manual")

    subs.add_parser("summary", help="Show performance summary").add_argument("--client-id", required=True)

    args = parser.parse_args()
    if args.command == "record":
        entry = PerformanceRecord(
            client_id=args.client_id,
            content_id=args.content_id,
            platform=args.platform,
            impressions=args.impressions,
            clicks=args.clicks,
            reactions=args.reactions,
            comments=args.comments,
            saves=args.saves,
            shares=args.shares,
            leads=args.leads,
            measurement_window=args.window,
            source=args.source,
        )
        record(entry)
        print(json.dumps({"recorded": True, "engagement_rate": entry.engagement_rate}, indent=2))
    elif args.command == "summary":
        records = list(latest_per_content(args.client_id).values())
        records.sort(key=lambda r: r.engagement_rate, reverse=True)
        print(json.dumps([
            {
                "content_id": r.content_id,
                "platform": r.platform,
                "impressions": r.impressions,
                "engagement_rate": r.engagement_rate,
                "ctr": r.click_through_rate,
            }
            for r in records
        ], indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
