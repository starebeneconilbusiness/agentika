"""
agentika content registry — tracks every published content item per client.

Append-only CSV at ~/.hermes/clients/{client_id}/analytics/content.csv
"""

from __future__ import annotations

import csv
import json
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


ANALYTICS_DIR = Path(os.environ.get("AGENTIKA_LEDGER_DIR", "~/.hermes/clients")).expanduser()


@dataclass
class ContentRecord:
    client_id: str
    campaign_id: str
    content_id: str
    platform: str
    format: str                        # "image" | "video" | "reel" | "text" | "carousel" | "email"
    topic: str
    version: int = 1
    published_at: str = ""             # ISO datetime string
    external_post_id: str = ""         # ID returned by the platform API
    status: str = "draft"              # "draft" | "published" | "failed" | "archived"
    created_at: float = field(default_factory=time.time)


_FIELDS = [
    "client_id", "campaign_id", "content_id", "platform", "format",
    "topic", "version", "published_at", "external_post_id", "status", "created_at",
]


def _path(client_id: str) -> Path:
    p = ANALYTICS_DIR / client_id / "analytics" / "content.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def record(entry: ContentRecord) -> None:
    """Append a content record to the client's CSV."""
    path = _path(entry.client_id)
    is_new = not path.exists()
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=_FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow({k: getattr(entry, k) for k in _FIELDS})


def read(client_id: str) -> list[ContentRecord]:
    """Read all content records for a client."""
    path = _path(client_id)
    if not path.exists():
        return []
    entries = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            entries.append(ContentRecord(
                client_id=row["client_id"],
                campaign_id=row["campaign_id"],
                content_id=row["content_id"],
                platform=row["platform"],
                format=row["format"],
                topic=row["topic"],
                version=int(row.get("version", 1)),
                published_at=row.get("published_at", ""),
                external_post_id=row.get("external_post_id", ""),
                status=row.get("status", "draft"),
                created_at=float(row.get("created_at", 0)),
            ))
    return entries


def mark_published(client_id: str, content_id: str, external_post_id: str = "") -> None:
    """Append an updated record marking a content item as published."""
    existing = [r for r in read(client_id) if r.content_id == content_id]
    if not existing:
        return
    base = existing[-1]
    updated = ContentRecord(
        client_id=base.client_id,
        campaign_id=base.campaign_id,
        content_id=base.content_id,
        platform=base.platform,
        format=base.format,
        topic=base.topic,
        version=base.version,
        published_at=datetime.now(timezone.utc).isoformat(),
        external_post_id=external_post_id,
        status="published",
    )
    record(updated)


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="agentika content registry")
    subs = parser.add_subparsers(dest="command")

    rec = subs.add_parser("record", help="Register a new content item")
    rec.add_argument("--client-id", required=True)
    rec.add_argument("--campaign-id", default="")
    rec.add_argument("--content-id", required=True)
    rec.add_argument("--platform", required=True)
    rec.add_argument("--format", required=True)
    rec.add_argument("--topic", required=True)
    rec.add_argument("--status", default="draft")

    pub = subs.add_parser("mark-published", help="Mark a content item as published")
    pub.add_argument("--client-id", required=True)
    pub.add_argument("--content-id", required=True)
    pub.add_argument("--post-id", default="")

    lst = subs.add_parser("list", help="List content records for a client")
    lst.add_argument("--client-id", required=True)
    lst.add_argument("--status", default="")

    args = parser.parse_args()
    if args.command == "record":
        entry = ContentRecord(
            client_id=args.client_id,
            campaign_id=args.campaign_id,
            content_id=args.content_id,
            platform=args.platform,
            format=args.format,
            topic=args.topic,
            status=args.status,
        )
        record(entry)
        print(json.dumps({"recorded": True, "content_id": entry.content_id}, indent=2))
    elif args.command == "mark-published":
        mark_published(args.client_id, args.content_id, args.post_id)
        print(json.dumps({"published": True, "content_id": args.content_id}, indent=2))
    elif args.command == "list":
        records = read(args.client_id)
        if args.status:
            records = [r for r in records if r.status == args.status]
        print(json.dumps([
            {"content_id": r.content_id, "platform": r.platform, "status": r.status,
             "published_at": r.published_at, "topic": r.topic}
            for r in records
        ], indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
