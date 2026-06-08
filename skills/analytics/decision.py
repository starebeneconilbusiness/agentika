"""
agentika decision log — records agent-made optimization decisions per content item.

Append-only CSV at ~/.hermes/clients/{client_id}/analytics/decisions.csv
"""

from __future__ import annotations

import csv
import json
import os
import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ANALYTICS_DIR = Path(os.environ.get("AGENTIKA_LEDGER_DIR", "~/.hermes/clients")).expanduser()

VALID_DECISIONS = {"continue", "stop", "iterate", "amplify"}


@dataclass
class DecisionRecord:
    client_id: str
    content_id: str
    decision: str           # "continue" | "stop" | "iterate" | "amplify"
    evidence: str           # metric/observation that drove this decision
    confidence: float       # 0.0–1.0
    budget_impact: float    # EUR: positive = spend, negative = save
    requires_approval: bool = False
    decided_at: str = field(default_factory=lambda: date.today().isoformat())
    decided_by: str = "strategist"
    timestamp: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        if self.decision not in VALID_DECISIONS:
            raise ValueError(f"decision must be one of {VALID_DECISIONS}, got {self.decision!r}")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0–1.0, got {self.confidence}")


_FIELDS = [
    "client_id", "content_id", "decision", "evidence",
    "confidence", "budget_impact", "requires_approval",
    "decided_at", "decided_by", "timestamp",
]


def _path(client_id: str) -> Path:
    p = ANALYTICS_DIR / client_id / "analytics" / "decisions.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def record(entry: DecisionRecord) -> None:
    """Append a decision record to the client's CSV."""
    path = _path(entry.client_id)
    is_new = not path.exists()
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=_FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow({
            "client_id": entry.client_id,
            "content_id": entry.content_id,
            "decision": entry.decision,
            "evidence": entry.evidence,
            "confidence": entry.confidence,
            "budget_impact": entry.budget_impact,
            "requires_approval": int(entry.requires_approval),
            "decided_at": entry.decided_at,
            "decided_by": entry.decided_by,
            "timestamp": entry.timestamp,
        })


def read(client_id: str) -> list[DecisionRecord]:
    """Read all decision records for a client."""
    path = _path(client_id)
    if not path.exists():
        return []
    entries = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            entries.append(DecisionRecord(
                client_id=row["client_id"],
                content_id=row["content_id"],
                decision=row["decision"],
                evidence=row["evidence"],
                confidence=float(row.get("confidence", 0.5)),
                budget_impact=float(row.get("budget_impact", 0.0)),
                requires_approval=bool(int(row.get("requires_approval", 0))),
                decided_at=row.get("decided_at", ""),
                decided_by=row.get("decided_by", "strategist"),
                timestamp=float(row.get("timestamp", 0)),
            ))
    return entries


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="agentika decision log")
    subs = parser.add_subparsers(dest="command")

    rec = subs.add_parser("record", help="Log a decision")
    rec.add_argument("--client-id", required=True)
    rec.add_argument("--content-id", required=True)
    rec.add_argument("--decision", required=True, choices=list(VALID_DECISIONS))
    rec.add_argument("--evidence", required=True)
    rec.add_argument("--confidence", type=float, default=0.7)
    rec.add_argument("--budget-impact", type=float, default=0.0)
    rec.add_argument("--requires-approval", action="store_true")
    rec.add_argument("--decided-by", default="strategist")

    lst = subs.add_parser("list", help="List decisions for a client")
    lst.add_argument("--client-id", required=True)

    args = parser.parse_args()
    if args.command == "record":
        entry = DecisionRecord(
            client_id=args.client_id,
            content_id=args.content_id,
            decision=args.decision,
            evidence=args.evidence,
            confidence=args.confidence,
            budget_impact=args.budget_impact,
            requires_approval=args.requires_approval,
            decided_by=args.decided_by,
        )
        record(entry)
        print(json.dumps({"recorded": True, "decision": entry.decision}, indent=2))
    elif args.command == "list":
        decisions = read(args.client_id)
        print(json.dumps([
            {"content_id": d.content_id, "decision": d.decision,
             "confidence": d.confidence, "decided_at": d.decided_at}
            for d in decisions
        ], indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
