#!/usr/bin/env python3
"""
agentika onboarding skill — structured client intake.

Commands:
  analyze    Parse free-form business description into structured intake
  questions  Return only missing or ambiguous required fields
  plan       Generate proposed Paperclip project and tasks (no writes)
  apply      Create project and tasks (use --dry-run to preview)

Schema version: 2
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import sys
from dataclasses import dataclass, field, asdict
from datetime import date, timedelta
from typing import Any

SCHEMA_VERSION = 2

REQUIRED_FIELDS = [
    "business_name", "industry", "products_services",
    "target_audience", "primary_goal", "monthly_budget_eur",
]

OPTIONAL_FIELDS = [
    "location", "current_channels", "brand_voice",
    "competitors", "email_list_size", "compliance_notes",
    "hard_spend_limit_eur", "connected_accounts", "prohibited_claims",
]


# ─── Schema ──────────────────────────────────────────────────────────────────

@dataclass
class ClientIntake:
    schema_version: int = SCHEMA_VERSION
    client_id: str = ""

    # Required
    business_name: str = ""
    industry: str = ""
    products_services: str = ""
    target_audience: str = ""
    primary_goal: str = ""
    monthly_budget_eur: float = 0.0

    # Optional
    location: str = ""
    current_channels: list[str] = field(default_factory=list)
    brand_voice: str = ""
    competitors: list[str] = field(default_factory=list)
    email_list_size: int = 0
    compliance_notes: str = ""
    hard_spend_limit_eur: float = 0.0

    # Connected platform accounts (populated after OAuth / credential setup)
    # Each entry: {"platform": "instagram", "account_id": "17841...", "username": "@acme"}
    connected_accounts: list[dict] = field(default_factory=list)

    # Claims the brand is legally or contractually prohibited from making
    prohibited_claims: list[str] = field(default_factory=list)

    # Metadata
    raw_description: str = ""
    extracted_at: str = ""
    missing_fields: list[str] = field(default_factory=list)
    field_confidence: dict[str, float] = field(default_factory=dict)

    def validate(self) -> list[str]:
        """Return list of missing required fields."""
        missing = []
        for f in REQUIRED_FIELDS:
            val = getattr(self, f, None)
            if not val or (isinstance(val, (int, float)) and val <= 0):
                missing.append(f)
        return missing

    def is_complete(self) -> bool:
        return len(self.validate()) == 0


def _generate_client_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]", "", name.lower())[:12]
    return f"cli_{slug}_{secrets.token_hex(4)}"


# ─── Extraction ───────────────────────────────────────────────────────────────

_INDUSTRY_KEYWORDS: dict[str, list[str]] = {
    "food_beverage": ["bakery", "restaurant", "cafe", "food", "beverage", "pizza", "bar"],
    "ecommerce": ["shop", "store", "ecommerce", "e-commerce", "sell", "product"],
    "saas": ["saas", "software", "app", "platform", "subscription", "api"],
    "local_service": ["salon", "gym", "studio", "clinic", "plumber", "electrician"],
    "fashion": ["fashion", "clothing", "apparel", "wear", "style", "brand"],
    "consulting": ["consultant", "consulting", "agency", "advisory", "coach"],
}

_GOAL_KEYWORDS: dict[str, list[str]] = {
    "grow_followers": ["follower", "following", "grow", "audience", "reach"],
    "generate_leads": ["lead", "client", "customer", "inquiry", "contact", "prospect"],
    "increase_sales": ["sale", "revenue", "purchase", "order", "conversion"],
    "brand_awareness": ["awareness", "visibility", "recognition", "known"],
    "foot_traffic": ["foot traffic", "walk-in", "visit", "location", "store"],
    "email_list": ["email list", "newsletter", "subscriber"],
}

_BUDGET_PATTERN = re.compile(r"[€$£]?\s*(\d+(?:[.,]\d+)?)\s*(?:€|EUR|USD|\$|/month|month)?", re.IGNORECASE)
_CHANNEL_KEYWORDS = ["instagram", "linkedin", "tiktok", "facebook", "youtube", "twitter", "x ", "email", "blog", "seo"]


def _extract_industry(text: str) -> tuple[str, float]:
    text_lower = text.lower()
    for industry, keywords in _INDUSTRY_KEYWORDS.items():
        matches = sum(1 for kw in keywords if kw in text_lower)
        if matches >= 1:
            return industry, min(0.5 + matches * 0.1, 1.0)
    return "", 0.0


def _extract_goal(text: str) -> tuple[str, float]:
    text_lower = text.lower()
    for goal, keywords in _GOAL_KEYWORDS.items():
        matches = sum(1 for kw in keywords if kw in text_lower)
        if matches >= 1:
            return goal, min(0.5 + matches * 0.15, 1.0)
    return "", 0.0


def _extract_budget(text: str) -> tuple[float, float]:
    matches = _BUDGET_PATTERN.findall(text)
    if matches:
        try:
            amount = float(matches[0].replace(",", "."))
            if 10 <= amount <= 100_000:
                return amount, 0.8
        except ValueError:
            pass
    return 0.0, 0.0


def _extract_channels(text: str) -> list[str]:
    text_lower = text.lower()
    return [ch for ch in _CHANNEL_KEYWORDS if ch.rstrip() in text_lower]


def extract_intake(raw: str, name: str = "") -> ClientIntake:
    """Parse free-form text into a structured ClientIntake."""
    intake = ClientIntake(
        raw_description=raw,
        extracted_at=date.today().isoformat(),
    )

    intake.business_name = name or raw.split(".")[0][:50].strip()
    intake.client_id = _generate_client_id(intake.business_name)

    industry, conf = _extract_industry(raw)
    intake.industry = industry
    intake.field_confidence["industry"] = conf

    goal, gconf = _extract_goal(raw)
    intake.primary_goal = goal
    intake.field_confidence["primary_goal"] = gconf

    budget, bconf = _extract_budget(raw)
    intake.monthly_budget_eur = budget
    intake.field_confidence["monthly_budget_eur"] = bconf

    channels = _extract_channels(raw)
    intake.current_channels = channels

    # Products/services and audience: low confidence extractions — mark them
    sentences = [s.strip() for s in raw.split(".") if len(s.strip()) > 10]
    if sentences:
        intake.products_services = sentences[0]
        intake.field_confidence["products_services"] = 0.3
    if len(sentences) > 1:
        intake.target_audience = sentences[1]
        intake.field_confidence["target_audience"] = 0.3

    intake.missing_fields = intake.validate()
    return intake


# ─── Campaign structure ───────────────────────────────────────────────────────

def build_campaign_structure(intake: ClientIntake) -> dict[str, Any]:
    today = date.today()
    week2 = today + timedelta(days=14)
    month_end = today + timedelta(days=30)

    tier1_eligible = intake.monthly_budget_eur > 0 and intake.monthly_budget_eur <= 30
    hard_limit = intake.hard_spend_limit_eur or intake.monthly_budget_eur

    return {
        "client_id": intake.client_id,
        "start_date": today.isoformat(),
        "tier0_end": week2.isoformat(),
        "month_end": month_end.isoformat(),
        "starting_tier": 0,
        "tier1_review_date": week2.isoformat(),
        "tier1_eligible": tier1_eligible,
        "budget_monthly_eur": intake.monthly_budget_eur,
        "hard_spend_limit_eur": hard_limit,
        "content_mix": {
            "educational": 0.40,
            "social_proof": 0.20,
            "behind_the_scenes": 0.20,
            "promotional": 0.20,
        },
    }


# ─── Paperclip task generation ───────────────────────────────────────────────

def build_tasks(intake: ClientIntake, campaign: dict[str, Any]) -> list[dict[str, Any]]:
    prefix = f"[{intake.client_id}]"
    return [
        {
            "title": f"{prefix} Research: competitive landscape",
            "assignee": "research",
            "description": (
                f"Research competitive landscape for {intake.business_name}.\n\n"
                f"Industry: {intake.industry}\n"
                f"Goal: {intake.primary_goal}\n\n"
                "Deliverables:\n"
                "- Top 5 competitors on 2–3 most relevant platforms\n"
                "- Posting frequency, formats, engagement rates\n"
                "- Content gaps and opportunities\n"
                "- 3 trending topics in this industry right now"
            ),
        },
        {
            "title": f"{prefix} Strategy: 30-day campaign plan",
            "assignee": "strategist",
            "description": (
                f"Create 30-day campaign plan for {intake.business_name}.\n\n"
                f"Primary goal: {intake.primary_goal}\n"
                f"Monthly budget: €{intake.monthly_budget_eur}\n"
                f"Tier 0 runs until: {campaign['tier0_end']}\n"
                f"Tier 1 review: {campaign['tier1_review_date']}\n\n"
                "Required output:\n"
                "- Channel selection (2–3 max) with rationale\n"
                "- Week 1 content calendar (5 posts)\n"
                "- KPI targets for week 2 review"
            ),
        },
        {
            "title": f"{prefix} Budget: open cost ledger",
            "assignee": "strategist",
            "description": (
                f"Open budget ledger for {intake.business_name}.\n\n"
                f"Monthly budget: €{intake.monthly_budget_eur}\n"
                f"Hard spend limit: €{campaign['hard_spend_limit_eur']}\n"
                "Starting tier: 0 (free organic)\n\n"
                "| Date | Tool | Description | Cost | Remaining |\n"
                "|------|------|-------------|------|-----------|\n"
            ),
        },
        {
            "title": f"{prefix} Tier 0: baseline organic (14 days)",
            "assignee": "strategist",
            "description": (
                f"Run Tier 0 organic content from {campaign['start_date']} to {campaign['tier0_end']}.\n\n"
                "Unlock criteria for Tier 1:\n"
                "- Average engagement rate ≥ 2%\n"
                "- 3x/week posting maintained\n"
                "- At least 1 inbound contact from organic\n\n"
                f"Review date: {campaign['tier1_review_date']}"
            ),
        },
    ]


# ─── Commands ─────────────────────────────────────────────────────────────────

def cmd_analyze(args: argparse.Namespace) -> None:
    intake = extract_intake(args.business, args.name or "")
    campaign = build_campaign_structure(intake)
    print(json.dumps({
        "intake": asdict(intake),
        "campaign_structure": campaign,
        "is_complete": intake.is_complete(),
        "missing_fields": intake.missing_fields,
    }, indent=2))


def cmd_questions(args: argparse.Namespace) -> None:
    intake = extract_intake(args.business, args.name or "")
    missing = intake.missing_fields
    low_confidence = [
        f for f, conf in intake.field_confidence.items() if conf < 0.5
    ]
    questions = []

    field_prompts = {
        "business_name": "What is the exact name of the business?",
        "industry": "What industry or sector is this business in?",
        "products_services": "What specific products or services do they offer?",
        "target_audience": "Who is the target audience (age, location, interests)?",
        "primary_goal": "What is the primary marketing goal in the next 30 days?",
        "monthly_budget_eur": "What is the monthly content production budget (€)?",
        "brand_voice": "How would you describe the brand's tone and voice?",
        "competitors": "Who are the 2–3 main competitors?",
    }

    for f in missing:
        questions.append({
            "field": f,
            "required": True,
            "question": field_prompts.get(f, f"Please provide: {f}"),
        })

    for f in low_confidence:
        if f not in missing:
            questions.append({
                "field": f,
                "required": False,
                "question": f"Can you confirm or clarify: {field_prompts.get(f, f)}",
                "extracted_value": getattr(intake, f, None),
                "confidence": intake.field_confidence.get(f, 0),
            })

    print(json.dumps({"questions": questions, "can_proceed": len(missing) == 0}, indent=2))


def cmd_plan(args: argparse.Namespace) -> None:
    intake = _load_or_extract(args)
    if not intake.is_complete():
        print(json.dumps({
            "error": "Intake incomplete — run 'questions' command first",
            "missing_fields": intake.missing_fields,
        }, indent=2))
        sys.exit(1)
    campaign = build_campaign_structure(intake)
    tasks = build_tasks(intake, campaign)
    print(json.dumps({
        "client_id": intake.client_id,
        "business_name": intake.business_name,
        "campaign_structure": campaign,
        "tasks_to_create": tasks,
        "task_count": len(tasks),
    }, indent=2))


def _find_existing_project(base_url: str, headers: dict, client_id: str) -> str | None:
    """Return Paperclip project_id if a project with this client_id already exists."""
    import urllib.request
    import urllib.error
    import urllib.parse
    url = f"{base_url}/api/v1/projects?identifier={urllib.parse.quote(client_id)}"
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.load(resp)
        # Accept list response or single object
        projects = data if isinstance(data, list) else data.get("projects", data.get("data", []))
        if isinstance(projects, list):
            for p in projects:
                if p.get("identifier") == client_id or p.get("id"):
                    return str(p["id"])
        elif isinstance(projects, dict) and projects.get("id"):
            return str(projects["id"])
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
    except Exception:
        pass
    return None


def cmd_apply(args: argparse.Namespace) -> None:
    intake = _load_or_extract(args)
    if not intake.is_complete():
        print(json.dumps({
            "error": "Intake incomplete",
            "missing_fields": intake.missing_fields,
        }, indent=2))
        sys.exit(1)

    campaign = build_campaign_structure(intake)
    tasks = build_tasks(intake, campaign)

    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "would_create": {
                "paperclip_project": {
                    "name": intake.business_name,
                    "client_id": intake.client_id,
                },
                "tasks": tasks,
                "client_env_path": f"~/.hermes/clients/{intake.client_id}/.env",
            }
        }, indent=2))
        return

    # Live apply: create Paperclip project via API (idempotent)
    paperclip_url = os.environ.get("PAPERCLIP_URL", "http://127.0.0.1:3100")
    paperclip_key = os.environ.get("PAPERCLIP_API_KEY", "")

    try:
        import urllib.request
        import urllib.error
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {paperclip_key}"}

        # Idempotency: check if project already exists before creating
        project_id = _find_existing_project(paperclip_url, headers, intake.client_id)
        already_existed = project_id is not None

        if not project_id:
            project_data = json.dumps({
                "name": f"{intake.client_id} — {intake.business_name}",
                "identifier": intake.client_id,
            }).encode()
            req = urllib.request.Request(
                f"{paperclip_url}/api/v1/projects",
                data=project_data,
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                project = json.load(resp)
            project_id = project["id"]

        created_tasks = []
        for task in tasks:
            task_data = json.dumps({
                "project_id": project_id,
                "title": task["title"],
                "description": task["description"],
                "assignee": task.get("assignee", ""),
            }).encode()
            treq = urllib.request.Request(f"{paperclip_url}/api/v1/tasks", data=task_data, headers=headers, method="POST")
            with urllib.request.urlopen(treq, timeout=10) as tr:
                created_tasks.append(json.load(tr))

        # Create client env dir
        client_dir = os.path.expanduser(f"~/.hermes/clients/{intake.client_id}")
        os.makedirs(client_dir, exist_ok=True)
        env_path = os.path.join(client_dir, ".env")
        if not os.path.exists(env_path):
            with open(env_path, "w") as f:
                f.write(f"CLIENT_ID={intake.client_id}\n")
                f.write(f"CLIENT_NAME={intake.business_name}\n")

        print(json.dumps({
            "dry_run": False,
            "idempotent": already_existed,
            "created": {
                "project_id": project_id,
                "client_id": intake.client_id,
                "tasks": [t.get("id", "") for t in created_tasks],
                "client_env": env_path,
            }
        }, indent=2))

    except Exception as e:
        print(json.dumps({"error": str(e), "tip": "Is Paperclip running? Is PAPERCLIP_URL correct?"}))
        sys.exit(1)


def _load_or_extract(args: argparse.Namespace) -> ClientIntake:
    if hasattr(args, "intake_file") and args.intake_file:
        with open(args.intake_file) as f:
            data = json.load(f)
        intake_data = data.get("intake", data)
        intake = ClientIntake(**{k: v for k, v in intake_data.items() if k in ClientIntake.__dataclass_fields__})
        return intake
    return extract_intake(args.business or "", args.name or "")


# ─── CLI ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="agentika onboarding skill")
    parser.add_argument("--intake-file", help="Path to saved intake JSON")
    subs = parser.add_subparsers(dest="command")

    for cmd in ("analyze", "questions", "plan"):
        p = subs.add_parser(cmd)
        p.add_argument("--business", default="")
        p.add_argument("--name", default="")
        p.add_argument("--intake-file", help="Load from saved intake JSON")

    ap = subs.add_parser("apply")
    ap.add_argument("--business", default="")
    ap.add_argument("--name", default="")
    ap.add_argument("--intake-file", help="Load from saved intake JSON")
    ap.add_argument("--dry-run", action="store_true", default=True, help="Preview without writing (default: true)")
    ap.add_argument("--live", action="store_true", help="Actually create project in Paperclip")

    args = parser.parse_args()
    if hasattr(args, "live") and args.live:
        args.dry_run = False

    dispatch = {
        "analyze": cmd_analyze,
        "questions": cmd_questions,
        "plan": cmd_plan,
        "apply": cmd_apply,
    }

    if not args.command:
        parser.print_help()
        sys.exit(1)

    dispatch[args.command](args)


if __name__ == "__main__":
    main()
