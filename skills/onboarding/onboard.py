#!/usr/bin/env python3
"""
agentika onboarding skill
Extracts structured data from a business description and scaffolds the Paperclip project.
"""

import argparse
import json
import os
import sys
from datetime import date, timedelta


def extract_intake(raw_description: str) -> dict:
    """Parse a free-form business description into structured intake data."""
    return {
        "raw": raw_description,
        "extracted_at": date.today().isoformat(),
        "status": "pending_review",
    }


def build_campaign_structure(intake: dict) -> dict:
    """Build the 30-day campaign skeleton from intake data."""
    today = date.today()
    week2_start = today + timedelta(days=14)
    month_end = today + timedelta(days=30)

    return {
        "start_date": today.isoformat(),
        "week2_review": week2_start.isoformat(),
        "end_date": month_end.isoformat(),
        "tier": 0,
        "tier_unlock_check": week2_start.isoformat(),
        "content_mix": {
            "educational": 0.40,
            "social_proof": 0.20,
            "behind_the_scenes": 0.20,
            "promotional": 0.20,
        },
    }


def print_paperclip_tasks(intake: dict, campaign: dict) -> None:
    """Print the Paperclip tasks to create for this client onboarding."""
    client_name = intake.get("business_name", "New Client")

    tasks = [
        {
            "title": f"[{client_name}] Strategy: 30-day campaign plan",
            "assignee": "strategist",
            "description": (
                f"Create the 30-day campaign plan based on the intake brief.\n\n"
                f"**Intake:**\n```\n{intake.get('raw', '')}\n```\n\n"
                f"**Required output:**\n"
                f"- Channel selection (2–3 channels) with rationale\n"
                f"- Week 1 content calendar (5 posts minimum)\n"
                f"- Budget allocation\n"
                f"- KPI targets for week 2 review on {campaign['tier_unlock_check']}"
            ),
        },
        {
            "title": f"[{client_name}] Research: competitive landscape",
            "assignee": "research",
            "description": (
                f"Research the competitive landscape for this client.\n\n"
                f"**Business:**\n{intake.get('raw', '')}\n\n"
                f"**Deliverables:**\n"
                f"- Top 5 competitors on the 2–3 most relevant platforms\n"
                f"- Their posting frequency, formats, engagement rates\n"
                f"- Content gaps and opportunities\n"
                f"- Trending topics in this industry right now"
            ),
        },
        {
            "title": f"[{client_name}] Budget: ledger opened",
            "assignee": "strategist",
            "description": (
                f"Open the budget ledger for this client.\n\n"
                f"Starting tier: 0 (free organic)\n"
                f"Tier 1 unlock review date: {campaign['tier_unlock_check']}\n\n"
                f"| Date | Tool | Description | Cost | Remaining |\n"
                f"|------|------|-------------|------|-----------|"
            ),
        },
        {
            "title": f"[{client_name}] Week 1: Tier 0 organic baseline",
            "assignee": "strategist",
            "description": (
                f"Run the first 14 days of Tier 0 organic content.\n\n"
                f"**Success criteria to unlock Tier 1:**\n"
                f"- Average engagement rate ≥ 2%\n"
                f"- Consistent 3x/week posting maintained\n"
                f"- At least 1 inbound contact from organic\n\n"
                f"Review date: {campaign['tier_unlock_check']}"
            ),
        },
    ]

    print(json.dumps({"client": client_name, "tasks_to_create": tasks}, indent=2))


def main():
    parser = argparse.ArgumentParser(description="agentika client onboarding skill")
    subparsers = parser.add_subparsers(dest="command")

    analyze_parser = subparsers.add_parser("analyze", help="Analyze a business description")
    analyze_parser.add_argument("--business", required=True, help="Business description")
    analyze_parser.add_argument("--name", default="New Client", help="Client name")

    scaffold_parser = subparsers.add_parser("scaffold", help="Scaffold Paperclip tasks")
    scaffold_parser.add_argument("--intake-file", help="Path to intake JSON file")
    scaffold_parser.add_argument("--business", help="Business description (alternative to file)")
    scaffold_parser.add_argument("--name", default="New Client", help="Client name")

    args = parser.parse_args()

    if args.command == "analyze":
        intake = extract_intake(args.business)
        intake["business_name"] = args.name
        campaign = build_campaign_structure(intake)
        print(json.dumps({"intake": intake, "campaign_structure": campaign}, indent=2))

    elif args.command == "scaffold":
        if args.intake_file:
            with open(args.intake_file) as f:
                data = json.load(f)
            intake = data.get("intake", {})
            campaign = data.get("campaign_structure", build_campaign_structure(intake))
        elif args.business:
            intake = extract_intake(args.business)
            intake["business_name"] = args.name
            campaign = build_campaign_structure(intake)
        else:
            print("ERROR: provide --intake-file or --business", file=sys.stderr)
            sys.exit(1)

        print_paperclip_tasks(intake, campaign)

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
