"""
agentika weekly analytics report — synthesizes performance, cost, and decisions.

Usage:
    python3 skills/analytics/report.py --client-id cli_xxx_yyyyyyyy
"""

from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from skills.analytics.performance import latest_per_content, read as read_perf
from skills.analytics.content_record import read as read_content
from skills.analytics.decision import read as read_decisions
from skills.analytics.ledger import summary as cost_summary, current_tier


def weekly_report(client_id: str) -> dict[str, Any]:
    """
    Generate a weekly analytics report for a client.

    Returns top/bottom 3 performers and recent decisions.
    Works with fixture data — reads CSVs from AGENTIKA_LEDGER_DIR.
    """
    today = date.today()
    week_start = (today - timedelta(days=7)).isoformat()

    # Performance: use latest snapshot per content item
    perf_by_content = latest_per_content(client_id)
    all_perf = list(perf_by_content.values())

    # Sort by engagement rate (descending)
    sorted_perf = sorted(all_perf, key=lambda r: r.engagement_rate, reverse=True)
    top3 = sorted_perf[:3]
    bottom3 = sorted_perf[-3:] if len(sorted_perf) >= 3 else sorted_perf

    # Content metadata
    content_map = {r.content_id: r for r in read_content(client_id)}

    def _perf_row(r: Any) -> dict:
        cr = content_map.get(r.content_id)
        return {
            "content_id": r.content_id,
            "platform": r.platform,
            "topic": cr.topic if cr else "",
            "format": cr.format if cr else "",
            "impressions": r.impressions,
            "engagement_rate": r.engagement_rate,
            "ctr": r.click_through_rate,
            "reactions": r.reactions,
            "shares": r.shares,
            "leads": r.leads,
        }

    # Decisions in the last 7 days
    all_decisions = read_decisions(client_id)
    recent_decisions = [
        {
            "content_id": d.content_id,
            "decision": d.decision,
            "evidence": d.evidence,
            "confidence": d.confidence,
            "budget_impact": d.budget_impact,
            "requires_approval": d.requires_approval,
            "decided_at": d.decided_at,
        }
        for d in all_decisions
        if d.decided_at >= week_start
    ]

    # Cost summary
    costs = cost_summary(client_id)
    tier = current_tier(client_id)

    # Coverage stats
    content_records = read_content(client_id)
    published_count = sum(1 for c in content_records if c.status == "published")
    platforms_active = list({r.platform for r in all_perf})

    return {
        "client_id": client_id,
        "report_date": today.isoformat(),
        "period": f"{week_start} → {today.isoformat()}",
        "summary": {
            "published_this_week": published_count,
            "platforms_active": platforms_active,
            "total_impressions": sum(r.impressions for r in all_perf),
            "avg_engagement_rate": (
                round(sum(r.engagement_rate for r in all_perf) / len(all_perf), 4)
                if all_perf else 0.0
            ),
            "total_leads": sum(r.leads for r in all_perf),
            "current_tier": tier,
            "month_spend_eur": costs.get("total_eur", 0.0),
        },
        "top_performers": [_perf_row(r) for r in top3],
        "bottom_performers": [_perf_row(r) for r in bottom3],
        "decisions": recent_decisions,
        "cost_by_tool": costs.get("by_tool", {}),
    }


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="agentika weekly report")
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--output", default="", help="Write JSON to file path (default: stdout)")
    args = parser.parse_args()

    report = weekly_report(args.client_id)
    output = json.dumps(report, indent=2)

    if args.output:
        Path(args.output).write_text(output)
        print(f"Report written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
