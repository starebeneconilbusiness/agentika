"""
agentika cost ledger — tracks spend per client, per tool, per content item.

Every entry in the ledger is immutable. The ledger is append-only.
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


LEDGER_DIR = Path(os.environ.get("AGENTIKA_LEDGER_DIR", "~/.hermes/clients")).expanduser()


@dataclass
class CostEntry:
    client_id: str
    content_id: str
    campaign_id: str
    tool: str
    category: str          # production | distribution | paid_media
    description: str
    cost_eur: float
    currency: str = "EUR"
    timestamp: float = field(default_factory=time.time)
    date_str: str = field(default_factory=lambda: date.today().isoformat())


def _ledger_path(client_id: str) -> Path:
    path = LEDGER_DIR / client_id / "analytics" / "ledger.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def record(entry: CostEntry) -> None:
    """Append a cost entry to the client's ledger CSV."""
    path = _ledger_path(entry.client_id)
    is_new = not path.exists()
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(asdict(entry).keys()))
        if is_new:
            writer.writeheader()
        writer.writerow(asdict(entry))


def read(client_id: str) -> list[CostEntry]:
    """Read all cost entries for a client."""
    path = _ledger_path(client_id)
    if not path.exists():
        return []
    entries = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            entries.append(CostEntry(
                client_id=row["client_id"],
                content_id=row["content_id"],
                campaign_id=row["campaign_id"],
                tool=row["tool"],
                category=row["category"],
                description=row["description"],
                cost_eur=float(row["cost_eur"]),
                currency=row.get("currency", "EUR"),
                timestamp=float(row.get("timestamp", 0)),
                date_str=row.get("date_str", ""),
            ))
    return entries


def summary(client_id: str) -> dict[str, Any]:
    """Return spend summary: total, by tool, by category, by date."""
    entries = read(client_id)
    if not entries:
        return {"client_id": client_id, "total_eur": 0.0, "by_tool": {}, "by_category": {}, "by_date": {}}

    total = sum(e.cost_eur for e in entries)
    by_tool: dict[str, float] = {}
    by_category: dict[str, float] = {}
    by_date: dict[str, float] = {}

    for e in entries:
        by_tool[e.tool] = by_tool.get(e.tool, 0.0) + e.cost_eur
        by_category[e.category] = by_category.get(e.category, 0.0) + e.cost_eur
        by_date[e.date_str] = by_date.get(e.date_str, 0.0) + e.cost_eur

    return {
        "client_id": client_id,
        "total_eur": round(total, 4),
        "by_tool": {k: round(v, 4) for k, v in sorted(by_tool.items(), key=lambda x: -x[1])},
        "by_category": {k: round(v, 4) for k, v in by_category.items()},
        "by_date": dict(sorted(by_date.items())),
    }


def current_tier(client_id: str, monthly_budget: float = 0.0) -> int:
    """Determine current spend tier based on this month's spend."""
    entries = [e for e in read(client_id) if e.date_str.startswith(date.today().strftime("%Y-%m"))]
    month_spend = sum(e.cost_eur for e in entries if e.category in ("production", "paid_media"))

    if month_spend == 0:
        return 0
    if month_spend <= 10:
        return 1
    if month_spend <= 50:
        return 2
    return 3


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="agentika cost ledger")
    subs = parser.add_subparsers(dest="command")

    r = subs.add_parser("record", help="Record a cost entry")
    r.add_argument("--client-id", required=True)
    r.add_argument("--content-id", required=True)
    r.add_argument("--campaign-id", default="")
    r.add_argument("--tool", required=True)
    r.add_argument("--category", required=True, choices=["production", "distribution", "paid_media"])
    r.add_argument("--description", required=True)
    r.add_argument("--cost", type=float, required=True)

    s = subs.add_parser("summary", help="Show spend summary for a client")
    s.add_argument("--client-id", required=True)

    t = subs.add_parser("tier", help="Show current spend tier for a client")
    t.add_argument("--client-id", required=True)
    t.add_argument("--budget", type=float, default=200.0)

    args = parser.parse_args()

    if args.command == "record":
        entry = CostEntry(
            client_id=args.client_id,
            content_id=args.content_id,
            campaign_id=args.campaign_id,
            tool=args.tool,
            category=args.category,
            description=args.description,
            cost_eur=args.cost,
        )
        record(entry)
        print(json.dumps({"recorded": True, "entry": asdict(entry)}, indent=2))

    elif args.command == "summary":
        print(json.dumps(summary(args.client_id), indent=2))

    elif args.command == "tier":
        tier = current_tier(args.client_id, args.budget)
        print(json.dumps({"client_id": args.client_id, "current_tier": tier}, indent=2))

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
