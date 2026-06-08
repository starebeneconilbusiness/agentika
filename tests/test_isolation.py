"""
Tests for cross-client isolation in the publish gateway.

Ensures that:
- Client A's account_id cannot be used with Client B's client_id
- Platforms not on a client's allowlist are rejected
- The audit log always records the requesting client_id (never leaks the other)
"""

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

_tmp_db = tempfile.mktemp(suffix=".isolation.db")
_tmp_clients = tempfile.mkdtemp()
os.environ["AGENTIKA_AUDIT_DB"] = _tmp_db
os.environ["AGENTIKA_CLIENTS_HOME"] = _tmp_clients
os.environ["AGENTIKA_PUBLISHING_ENABLED"] = "true"
os.environ["AGENTIKA_DRY_RUN"] = "true"

import secrets
import sqlite3

import gateway.validate as gv


def _fresh_key() -> str:
    return f"idem_{secrets.token_hex(4)}"


def _write_config(client_id: str, allowed_accounts: dict, max_tier: int = 3) -> None:
    client_dir = Path(_tmp_clients) / client_id
    client_dir.mkdir(parents=True, exist_ok=True)
    (client_dir / "config.json").write_text(json.dumps({
        "allowed_accounts": allowed_accounts,
        "max_tier": max_tier,
    }))


CLIENT_A = "cli_clienta_aaaaaaaa"
CLIENT_B = "cli_clientb_bbbbbbbb"
ACCOUNT_A_LI = "urn:li:organization:11111111"
ACCOUNT_B_LI = "urn:li:organization:22222222"


class TestCrossClientAllowlist:
    def setup_method(self):
        os.environ["AGENTIKA_CLIENTS_HOME"] = _tmp_clients
        _write_config(CLIENT_A, {"linkedin": [ACCOUNT_A_LI]})
        _write_config(CLIENT_B, {"linkedin": [ACCOUNT_B_LI]})

    def test_client_a_own_account_approved(self):
        req = {
            "client_id": CLIENT_A,
            "platform": "linkedin",
            "account_id": ACCOUNT_A_LI,
            "content_id": "cnt_a001",
            "approval_id": "apr_a001",
            "idempotency_key": _fresh_key(),
            "payload": {"text": "Hello from A"},
        }
        result = gv.validate_request(req, dry_run=True)
        assert result.approved is True

    def test_client_a_account_rejected_for_client_b(self):
        """Client B tries to publish using Client A's LinkedIn account."""
        req = {
            "client_id": CLIENT_B,
            "platform": "linkedin",
            "account_id": ACCOUNT_A_LI,  # Client A's account, not B's
            "content_id": "cnt_b001",
            "approval_id": "apr_b001",
            "idempotency_key": _fresh_key(),
            "payload": {"text": "Attempt cross-client post"},
        }
        result = gv.validate_request(req, dry_run=True)
        assert result.approved is False
        assert any("allowlist" in e.lower() or "not on" in e.lower() for e in result.errors)

    def test_client_b_own_account_approved(self):
        req = {
            "client_id": CLIENT_B,
            "platform": "linkedin",
            "account_id": ACCOUNT_B_LI,
            "content_id": "cnt_b002",
            "approval_id": "apr_b002",
            "idempotency_key": _fresh_key(),
            "payload": {"text": "Hello from B"},
        }
        result = gv.validate_request(req, dry_run=True)
        assert result.approved is True

    def test_client_b_account_rejected_for_client_a(self):
        """Client A tries to publish using Client B's LinkedIn account."""
        req = {
            "client_id": CLIENT_A,
            "platform": "linkedin",
            "account_id": ACCOUNT_B_LI,  # Client B's account
            "content_id": "cnt_a002",
            "approval_id": "apr_a002",
            "idempotency_key": _fresh_key(),
            "payload": {"text": "Attempt cross-client post"},
        }
        result = gv.validate_request(req, dry_run=True)
        assert result.approved is False
        assert any("allowlist" in e.lower() or "not on" in e.lower() for e in result.errors)


class TestPlatformNotOnAllowlist:
    def setup_method(self):
        os.environ["AGENTIKA_CLIENTS_HOME"] = _tmp_clients
        # Client only has LinkedIn allowed, not Instagram
        _write_config(CLIENT_A, {"linkedin": [ACCOUNT_A_LI]})

    def test_unlisted_platform_rejected(self):
        req = {
            "client_id": CLIENT_A,
            "platform": "instagram",
            "account_id": "17841400000000",
            "content_id": "cnt_a003",
            "approval_id": "apr_a003",
            "idempotency_key": _fresh_key(),
            "payload": {"caption": "test"},
        }
        result = gv.validate_request(req, dry_run=True)
        assert result.approved is False
        assert any("instagram" in e.lower() or "no allowed" in e.lower() for e in result.errors)

    def test_allowed_platform_approved(self):
        req = {
            "client_id": CLIENT_A,
            "platform": "linkedin",
            "account_id": ACCOUNT_A_LI,
            "content_id": "cnt_a004",
            "approval_id": "apr_a004",
            "idempotency_key": _fresh_key(),
            "payload": {"text": "Allowed"},
        }
        result = gv.validate_request(req, dry_run=True)
        assert result.approved is True


class TestAuditLogIsolation:
    def setup_method(self):
        os.environ["AGENTIKA_CLIENTS_HOME"] = _tmp_clients

    def test_audit_log_records_requesting_client_id(self):
        """The audit log entry must contain the requesting client's client_id."""
        _write_config(CLIENT_A, {"linkedin": [ACCOUNT_A_LI]})
        key = _fresh_key()
        req = {
            "client_id": CLIENT_A,
            "platform": "linkedin",
            "account_id": ACCOUNT_A_LI,
            "content_id": "cnt_audit001",
            "approval_id": "apr_audit001",
            "idempotency_key": key,
            "payload": {"text": "Audit test"},
        }
        gv.validate_request(req, dry_run=True)

        conn = sqlite3.connect(_tmp_db)
        rows = conn.execute(
            "SELECT client_id FROM audit_log WHERE idempotency_key = ?", (key,)
        ).fetchall()
        conn.close()

        assert len(rows) >= 1
        assert rows[0][0] == CLIENT_A

    def test_rejected_request_also_logged(self):
        """Even rejected requests must appear in the audit log."""
        _write_config(CLIENT_B, {"linkedin": [ACCOUNT_B_LI]})
        key = _fresh_key()
        req = {
            "client_id": CLIENT_B,
            "platform": "linkedin",
            "account_id": ACCOUNT_A_LI,  # wrong account → rejected
            "content_id": "cnt_audit002",
            "approval_id": "apr_audit002",
            "idempotency_key": key,
            "payload": {"text": "Rejected post"},
        }
        result = gv.validate_request(req, dry_run=True)
        assert result.approved is False

        conn = sqlite3.connect(_tmp_db)
        rows = conn.execute(
            "SELECT client_id, approved FROM audit_log WHERE idempotency_key = ?", (key,)
        ).fetchall()
        conn.close()

        assert len(rows) >= 1
        assert rows[0][0] == CLIENT_B
        assert rows[0][1] == 0  # approved=0 (rejected)

    def test_audit_log_does_not_contain_other_client_data(self):
        """Querying Client A's audit entries must not return Client B's records."""
        _write_config(CLIENT_A, {"linkedin": [ACCOUNT_A_LI]})
        _write_config(CLIENT_B, {"linkedin": [ACCOUNT_B_LI]})

        key_a = _fresh_key()
        key_b = _fresh_key()

        gv.validate_request({
            "client_id": CLIENT_A,
            "platform": "linkedin",
            "account_id": ACCOUNT_A_LI,
            "content_id": "cnt_sep001",
            "approval_id": "apr_sep001",
            "idempotency_key": key_a,
            "payload": {},
        }, dry_run=True)

        gv.validate_request({
            "client_id": CLIENT_B,
            "platform": "linkedin",
            "account_id": ACCOUNT_B_LI,
            "content_id": "cnt_sep002",
            "approval_id": "apr_sep002",
            "idempotency_key": key_b,
            "payload": {},
        }, dry_run=True)

        conn = sqlite3.connect(_tmp_db)
        rows_a = conn.execute(
            "SELECT client_id FROM audit_log WHERE client_id = ? AND idempotency_key = ?",
            (CLIENT_A, key_a),
        ).fetchall()
        rows_b_in_a_query = conn.execute(
            "SELECT client_id FROM audit_log WHERE client_id = ? AND idempotency_key = ?",
            (CLIENT_A, key_b),
        ).fetchall()
        conn.close()

        assert len(rows_a) >= 1
        assert rows_b_in_a_query == []  # Client B's key not visible in Client A's query
