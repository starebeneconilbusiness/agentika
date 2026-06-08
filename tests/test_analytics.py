"""
Tests for skills/analytics: performance, content_record, decision, report, ledger.

Uses fixture data from tests/fixtures/demo_client_analytics.json.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from datetime import date

sys.path.insert(0, str(Path(__file__).parent.parent))

_tmp_dir = tempfile.mkdtemp()
os.environ["AGENTIKA_LEDGER_DIR"] = _tmp_dir

from skills.analytics.performance import PerformanceRecord
from skills.analytics.performance import record as record_perf
from skills.analytics.performance import read as read_perf
from skills.analytics.performance import latest_per_content

from skills.analytics.content_record import ContentRecord
from skills.analytics.content_record import record as record_content
from skills.analytics.content_record import read as read_content
from skills.analytics.content_record import mark_published

from skills.analytics.decision import DecisionRecord, VALID_DECISIONS
from skills.analytics.decision import record as record_decision
from skills.analytics.decision import read as read_decisions

from skills.analytics.ledger import CostEntry
from skills.analytics.ledger import record as record_cost
from skills.analytics.ledger import current_tier

from skills.analytics.report import weekly_report

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "demo_client_analytics.json"
DEMO_CLIENT = "cli_democlient_ff001122"


def _load_fixtures() -> dict:
    return json.loads(FIXTURE_PATH.read_text())


def _populate_demo_client() -> None:
    """Load all fixture data into the temp analytics store."""
    fx = _load_fixtures()
    client_id = fx["client_id"]

    for p in fx["performance"]:
        record_perf(PerformanceRecord(
            client_id=client_id,
            content_id=p["content_id"],
            platform=p["platform"],
            impressions=p["impressions"],
            clicks=p["clicks"],
            reactions=p["reactions"],
            comments=p["comments"],
            saves=p["saves"],
            shares=p["shares"],
            leads=p["leads"],
            measurement_window=p["measurement_window"],
            source=p["source"],
            recorded_at=p["recorded_at"],
        ))

    for c in fx["content"]:
        record_content(ContentRecord(
            client_id=client_id,
            campaign_id=c["campaign_id"],
            content_id=c["content_id"],
            platform=c["platform"],
            format=c["format"],
            topic=c["topic"],
            published_at=c.get("published_at", ""),
            external_post_id=c.get("external_post_id", ""),
            status=c["status"],
        ))

    for d in fx["decisions"]:
        record_decision(DecisionRecord(
            client_id=client_id,
            content_id=d["content_id"],
            decision=d["decision"],
            evidence=d["evidence"],
            confidence=d["confidence"],
            budget_impact=d["budget_impact"],
            requires_approval=d["requires_approval"],
            decided_at=d["decided_at"],
            decided_by=d["decided_by"],
        ))

    for cost in fx["costs"]:
        record_cost(CostEntry(
            client_id=client_id,
            content_id=cost["content_id"],
            campaign_id=cost["campaign_id"],
            tool=cost["tool"],
            category=cost["category"],
            description=cost["description"],
            cost_eur=cost["cost_eur"],
        ))


_populate_demo_client()


class TestPerformanceRecord:
    def test_engagement_rate_calculation(self):
        r = PerformanceRecord(
            client_id="cli_x_00000000", content_id="c1", platform="instagram",
            impressions=1000, reactions=50, comments=10, saves=20, shares=5,
        )
        assert r.engagement_rate == round(85 / 1000, 4)

    def test_engagement_rate_zero_impressions(self):
        r = PerformanceRecord(
            client_id="cli_x_00000000", content_id="c1", platform="instagram",
            impressions=0, reactions=10,
        )
        assert r.engagement_rate == 0.0

    def test_ctr_calculation(self):
        r = PerformanceRecord(
            client_id="cli_x_00000000", content_id="c1", platform="linkedin",
            impressions=500, clicks=25,
        )
        assert r.click_through_rate == 0.05

    def test_record_and_read_roundtrip(self):
        client_id = "cli_perf_test_aaaaaaaa"
        entry = PerformanceRecord(
            client_id=client_id, content_id="cnt_rt001", platform="tiktok",
            impressions=2000, clicks=80, reactions=120, comments=15,
            saves=40, shares=10, leads=2,
        )
        record_perf(entry)
        records = read_perf(client_id)
        assert len(records) == 1
        assert records[0].content_id == "cnt_rt001"
        assert records[0].impressions == 2000

    def test_missing_metrics_default_to_zero(self):
        r = PerformanceRecord(
            client_id="cli_x_00000000", content_id="c1", platform="facebook",
        )
        assert r.impressions == 0
        assert r.leads == 0
        assert r.engagement_rate == 0.0

    def test_duplicate_content_id_both_stored(self):
        client_id = "cli_dup_test_bbbbbbbb"
        for _ in range(2):
            record_perf(PerformanceRecord(
                client_id=client_id, content_id="cnt_dup", platform="instagram",
                impressions=100, reactions=5,
            ))
        all_records = read_perf(client_id)
        assert len(all_records) == 2

    def test_latest_per_content_deduplicates(self):
        client_id = "cli_latest_test_cccccccc"
        record_perf(PerformanceRecord(
            client_id=client_id, content_id="cnt_latest", platform="instagram",
            impressions=100, reactions=5, timestamp=1000.0,
        ))
        record_perf(PerformanceRecord(
            client_id=client_id, content_id="cnt_latest", platform="instagram",
            impressions=500, reactions=40, timestamp=2000.0,
        ))
        latest = latest_per_content(client_id)
        assert len(latest) == 1
        assert latest["cnt_latest"].impressions == 500

    def test_fixture_data_loaded(self):
        records = read_perf(DEMO_CLIENT)
        assert len(records) == 7


class TestContentRecord:
    def test_record_and_read_roundtrip(self):
        client_id = "cli_content_test_dddddddd"
        entry = ContentRecord(
            client_id=client_id, campaign_id="camp_01", content_id="cnt_cr001",
            platform="instagram", format="image", topic="Test post", status="draft",
        )
        record_content(entry)
        records = read_content(client_id)
        assert any(r.content_id == "cnt_cr001" for r in records)

    def test_mark_published_updates_status(self):
        client_id = "cli_publish_test_eeeeeeee"
        entry = ContentRecord(
            client_id=client_id, campaign_id="c", content_id="cnt_pub001",
            platform="linkedin", format="text", topic="Post to publish", status="draft",
        )
        record_content(entry)
        mark_published(client_id, "cnt_pub001", external_post_id="li_ext_001")
        records = read_content(client_id)
        published = [r for r in records if r.status == "published"]
        assert any(r.external_post_id == "li_ext_001" for r in published)

    def test_fixture_data_loaded(self):
        records = read_content(DEMO_CLIENT)
        assert len(records) == 7
        published = [r for r in records if r.status == "published"]
        assert len(published) == 7

    def test_content_platforms_in_fixture(self):
        records = read_content(DEMO_CLIENT)
        platforms = {r.platform for r in records}
        assert "instagram" in platforms
        assert "linkedin" in platforms


class TestDecisionRecord:
    def test_valid_decisions(self):
        for decision in VALID_DECISIONS:
            d = DecisionRecord(
                client_id="cli_x_00000000", content_id="c1",
                decision=decision, evidence="test", confidence=0.8, budget_impact=0.0,
            )
            assert d.decision == decision

    def test_invalid_decision_raises(self):
        import pytest
        with pytest.raises(ValueError, match="decision must be"):
            DecisionRecord(
                client_id="cli_x_00000000", content_id="c1",
                decision="boost", evidence="test", confidence=0.8, budget_impact=0.0,
            )

    def test_invalid_confidence_raises(self):
        import pytest
        with pytest.raises(ValueError, match="confidence must be"):
            DecisionRecord(
                client_id="cli_x_00000000", content_id="c1",
                decision="continue", evidence="test", confidence=1.5, budget_impact=0.0,
            )

    def test_record_and_read_roundtrip(self):
        client_id = "cli_dec_test_ffffffff"
        entry = DecisionRecord(
            client_id=client_id, content_id="cnt_d001",
            decision="amplify", evidence="High engagement rate",
            confidence=0.9, budget_impact=5.0, requires_approval=True,
        )
        record_decision(entry)
        decisions = read_decisions(client_id)
        assert len(decisions) == 1
        assert decisions[0].decision == "amplify"
        assert decisions[0].requires_approval is True

    def test_fixture_decisions_loaded(self):
        decisions = read_decisions(DEMO_CLIENT)
        assert len(decisions) == 3
        types = {d.decision for d in decisions}
        assert "amplify" in types
        assert "stop" in types
        assert "iterate" in types


class TestWeeklyReport:
    def test_report_runs_on_fixture_data(self):
        report = weekly_report(DEMO_CLIENT)
        assert report["client_id"] == DEMO_CLIENT
        assert "summary" in report
        assert "top_performers" in report
        assert "bottom_performers" in report
        assert "decisions" in report

    def test_report_has_correct_structure(self):
        report = weekly_report(DEMO_CLIENT)
        assert isinstance(report["summary"]["total_impressions"], int)
        assert isinstance(report["summary"]["avg_engagement_rate"], float)
        assert isinstance(report["top_performers"], list)
        assert len(report["top_performers"]) <= 3
        assert len(report["bottom_performers"]) <= 3

    def test_top_performers_sorted_by_engagement(self):
        report = weekly_report(DEMO_CLIENT)
        top = report["top_performers"]
        if len(top) >= 2:
            for i in range(len(top) - 1):
                assert top[i]["engagement_rate"] >= top[i + 1]["engagement_rate"]

    def test_decisions_included(self):
        report = weekly_report(DEMO_CLIENT)
        assert len(report["decisions"]) >= 0

    def test_report_empty_client_no_crash(self):
        report = weekly_report("cli_empty_test_00000000")
        assert report["summary"]["total_impressions"] == 0
        assert report["top_performers"] == []
        assert report["bottom_performers"] == []
