"""Tests for skills/onboarding/onboard.py"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from skills.onboarding.onboard import (
    extract_intake,
    build_campaign_structure,
    build_tasks,
    ClientIntake,
    _generate_client_id,
)


class TestClientIdGeneration:
    def test_format(self):
        cid = _generate_client_id("My Bakery")
        parts = cid.split("_")
        assert parts[0] == "cli"
        assert len(parts) == 3
        assert len(parts[2]) == 8
        assert all(c in "0123456789abcdef" for c in parts[2])

    def test_slug_lowercased(self):
        cid = _generate_client_id("Pane E Pace")
        assert cid.startswith("cli_paneepace_") or cid.startswith("cli_pane")

    def test_unique(self):
        ids = {_generate_client_id("Test") for _ in range(20)}
        assert len(ids) == 20


class TestExtraction:
    def test_industry_food(self):
        intake = extract_intake("artisan bakery in Milan selling sourdough bread")
        assert intake.industry == "food_beverage"
        assert intake.field_confidence["industry"] > 0.5

    def test_industry_saas(self):
        intake = extract_intake("SaaS platform for project management subscription")
        assert intake.industry == "saas"

    def test_goal_followers(self):
        intake = extract_intake("goal is to grow followers and audience on social media")
        assert intake.primary_goal == "grow_followers"

    def test_goal_sales(self):
        intake = extract_intake("increase revenue and sales for ecommerce")
        assert intake.primary_goal == "increase_sales"

    def test_budget_extraction(self):
        intake = extract_intake("budget of €200 per month for marketing")
        assert intake.monthly_budget_eur == 200.0
        assert intake.field_confidence["monthly_budget_eur"] > 0.5

    def test_budget_not_found(self):
        intake = extract_intake("bakery in Milan with sourdough bread")
        assert intake.monthly_budget_eur == 0.0

    def test_channels_extracted(self):
        intake = extract_intake("currently active on Instagram and LinkedIn")
        assert "instagram" in intake.current_channels
        assert "linkedin" in intake.current_channels

    def test_client_id_generated(self):
        intake = extract_intake("bakery", "My Bakery")
        assert intake.client_id.startswith("cli_")

    def test_extracted_at_set(self):
        intake = extract_intake("any business")
        assert intake.extracted_at != ""

    def test_raw_preserved(self):
        raw = "unique description text xyz"
        intake = extract_intake(raw)
        assert intake.raw_description == raw


class TestValidation:
    def test_complete_intake_passes(self):
        intake = ClientIntake(
            business_name="Pane e Pace",
            industry="food_beverage",
            products_services="sourdough bread",
            target_audience="locals 25-45",
            primary_goal="grow_followers",
            monthly_budget_eur=150.0,
        )
        assert intake.is_complete()
        assert intake.validate() == []

    def test_missing_required_field(self):
        intake = ClientIntake(
            business_name="Test",
            industry="food",
            products_services="bread",
            target_audience="adults",
            # missing primary_goal
            monthly_budget_eur=100.0,
        )
        missing = intake.validate()
        assert "primary_goal" in missing

    def test_zero_budget_is_missing(self):
        intake = ClientIntake(
            business_name="Test",
            industry="saas",
            products_services="software",
            target_audience="businesses",
            primary_goal="generate_leads",
            monthly_budget_eur=0.0,
        )
        assert "monthly_budget_eur" in intake.validate()


class TestCampaignStructure:
    def test_dates_ordered(self):
        intake = ClientIntake(
            business_name="Test", industry="saas",
            products_services="app", target_audience="devs",
            primary_goal="generate_leads", monthly_budget_eur=200,
            client_id="cli_test_a1b2c3d4",
        )
        campaign = build_campaign_structure(intake)
        assert campaign["start_date"] < campaign["tier0_end"]
        assert campaign["tier0_end"] < campaign["month_end"]

    def test_content_mix_sums_to_one(self):
        intake = ClientIntake(client_id="cli_test_a1b2c3d4", monthly_budget_eur=100)
        campaign = build_campaign_structure(intake)
        total = sum(campaign["content_mix"].values())
        assert abs(total - 1.0) < 0.001

    def test_hard_limit_defaults_to_budget(self):
        intake = ClientIntake(client_id="cli_test_a1b2c3d4", monthly_budget_eur=200)
        campaign = build_campaign_structure(intake)
        assert campaign["hard_spend_limit_eur"] == 200


class TestTaskGeneration:
    def test_task_count(self):
        intake = ClientIntake(
            business_name="Test Co",
            client_id="cli_testco_a1b2c3d4",
            monthly_budget_eur=200,
        )
        campaign = build_campaign_structure(intake)
        tasks = build_tasks(intake, campaign)
        assert len(tasks) == 4

    def test_tasks_contain_client_id(self):
        intake = ClientIntake(
            business_name="Test Co",
            client_id="cli_testco_a1b2c3d4",
            monthly_budget_eur=200,
        )
        campaign = build_campaign_structure(intake)
        tasks = build_tasks(intake, campaign)
        for task in tasks:
            assert "cli_testco_a1b2c3d4" in task["title"]

    def test_task_assignees_set(self):
        intake = ClientIntake(client_id="cli_test_a1b2c3d4", monthly_budget_eur=100)
        campaign = build_campaign_structure(intake)
        tasks = build_tasks(intake, campaign)
        assert all(t.get("assignee") for t in tasks)


class TestReOnboarding:
    def test_different_clients_different_ids(self):
        a = extract_intake("bakery in Milan", "Pane e Pace")
        b = extract_intake("SaaS startup", "TaskFlow")
        assert a.client_id != b.client_id

    def test_incomplete_intake_reports_missing(self):
        intake = extract_intake("something vague without budget or goal")
        assert len(intake.missing_fields) > 0
